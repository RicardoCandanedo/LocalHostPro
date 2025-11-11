import logging
import threading
import time
import psutil
import smtplib
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json

class SystemMonitor:
    """Sistema de monitorización y alertas del servidor"""
    
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.monitoring_enabled = self.config_manager.get('monitoring.enabled', True)
        self.alert_thresholds = self.config_manager.get('monitoring.alert_thresholds', {})
        self.email_config = self.config_manager.get('monitoring.email_alerts', {})
        
        self.metrics_history: Dict[str, List] = {
            'cpu_percent': [],
            'memory_percent': [],
            'disk_usage': [],
            'active_connections': []
        }
        
        self.alerts: List[Dict] = []
        self.monitor_thread = None
        self.is_running = False
        
        # Configuración por defecto de thresholds
        self.default_thresholds = {
            'cpu_warning': 80,
            'cpu_critical': 95,
            'memory_warning': 85,
            'memory_critical': 95,
            'disk_warning': 80,
            'disk_critical': 90,
            'connections_warning': 1000,
            'connections_critical': 2000
        }
        
        self.alert_thresholds = {**self.default_thresholds, **self.alert_thresholds}
        
        logging.info("SystemMonitor inicializado")
    
    def start_monitoring(self):
        """Inicia la monitorización del sistema"""
        if not self.monitoring_enabled:
            return
        
        self.is_running = True
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitor_thread.start()
        logging.info("Monitorización del sistema iniciada")
    
    def stop_monitoring(self):
        """Detiene la monitorización del sistema"""
        self.is_running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        logging.info("Monitorización del sistema detenida")
    
    def _monitoring_loop(self):
        """Loop principal de monitorización"""
        check_interval = self.config_manager.get('monitoring.check_interval', 60)  # segundos
        
        while self.is_running:
            try:
                self._collect_metrics()
                self._check_thresholds()
                self._cleanup_old_metrics()
                
                time.sleep(check_interval)
                
            except Exception as e:
                logging.error(f"Error en loop de monitorización: {e}")
                time.sleep(30)  # Reintentar después de 30 segundos
    
    def _collect_metrics(self):
        """Recolecta métricas del sistema"""
        try:
            timestamp = datetime.now()
            
            # CPU
            cpu_percent = psutil.cpu_percent(interval=1)
            self._add_metric('cpu_percent', {'value': cpu_percent, 'timestamp': timestamp})
            
            # Memoria
            memory = psutil.virtual_memory()
            self._add_metric('memory_percent', {'value': memory.percent, 'timestamp': timestamp})
            
            # Disco
            disk = psutil.disk_usage('/')
            self._add_metric('disk_usage', {'value': disk.percent, 'timestamp': timestamp})
            
            # Conexiones de red (estimación)
            connections = len(psutil.net_connections())
            self._add_metric('active_connections', {'value': connections, 'timestamp': timestamp})
            
            # Log de métricas cada 10 minutos
            if timestamp.minute % 10 == 0:
                logging.info(f"Métricas del sistema - CPU: {cpu_percent}%, Memoria: {memory.percent}%, "
                           f"Disco: {disk.percent}%, Conexiones: {connections}")
                
        except Exception as e:
            logging.error(f"Error recolectando métricas: {e}")
    
    def _add_metric(self, metric_name: str, data: Dict):
        """Agrega una métrica al historial"""
        if metric_name in self.metrics_history:
            self.metrics_history[metric_name].append(data)
            
            # Mantener solo las últimas 1000 entradas por métrica
            if len(self.metrics_history[metric_name]) > 1000:
                self.metrics_history[metric_name] = self.metrics_history[metric_name][-1000:]
    
    def _check_thresholds(self):
        """Verifica si se exceden los umbrales de alerta"""
        current_metrics = self.get_current_metrics()
        
        # Verificar CPU
        cpu = current_metrics.get('cpu_percent', 0)
        if cpu >= self.alert_thresholds['cpu_critical']:
            self._trigger_alert('CRITICAL', f"Uso crítico de CPU: {cpu}%", 'cpu')
        elif cpu >= self.alert_thresholds['cpu_warning']:
            self._trigger_alert('WARNING', f"Uso alto de CPU: {cpu}%", 'cpu')
        
        # Verificar Memoria
        memory = current_metrics.get('memory_percent', 0)
        if memory >= self.alert_thresholds['memory_critical']:
            self._trigger_alert('CRITICAL', f"Uso crítico de memoria: {memory}%", 'memory')
        elif memory >= self.alert_thresholds['memory_warning']:
            self._trigger_alert('WARNING', f"Uso alto de memoria: {memory}%", 'memory')
        
        # Verificar Disco
        disk = current_metrics.get('disk_usage', 0)
        if disk >= self.alert_thresholds['disk_critical']:
            self._trigger_alert('CRITICAL', f"Uso crítico de disco: {disk}%", 'disk')
        elif disk >= self.alert_thresholds['disk_warning']:
            self._trigger_alert('WARNING', f"Uso alto de disco: {disk}%", 'disk')
        
        # Verificar Conexiones
        connections = current_metrics.get('active_connections', 0)
        if connections >= self.alert_thresholds['connections_critical']:
            self._trigger_alert('CRITICAL', f"Número crítico de conexiones: {connections}", 'network')
        elif connections >= self.alert_thresholds['connections_warning']:
            self._trigger_alert('WARNING', f"Número alto de conexiones: {connections}", 'network')
    
    def _trigger_alert(self, level: str, message: str, component: str):
        """Dispara una alerta"""
        alert = {
            'level': level,
            'message': message,
            'component': component,
            'timestamp': datetime.now(),
            'acknowledged': False
        }
        
        # Verificar si ya existe una alerta similar reciente
        recent_alerts = [a for a in self.alerts 
                        if a['component'] == component and 
                        a['level'] == level and
                        (datetime.now() - a['timestamp']).total_seconds() < 300]  # 5 minutos
        
        if not recent_alerts:
            self.alerts.append(alert)
            logging.warning(f"Alerta {level}: {message}")
            
            # Enviar notificación por email si está configurado
            if self.email_config.get('enabled', False):
                self._send_email_alert(alert)
    
    def _send_email_alert(self, alert: Dict):
        """Envía una alerta por email"""
        try:
            smtp_config = self.email_config.get('smtp', {})
            
            if not all(key in smtp_config for key in ['server', 'port', 'username', 'password', 'to']):
                logging.warning("Configuración de email incompleta para enviar alertas")
                return
            
            msg = MimeMultipart()
            msg['From'] = smtp_config['username']
            msg['To'] = smtp_config['to']
            msg['Subject'] = f"🚨 Alerta {alert['level']} - LocalHost Pro"
            
            body = f"""
            Sistema: LocalHost Pro
            Nivel: {alert['level']}
            Componente: {alert['component']}
            Mensaje: {alert['message']}
            Timestamp: {alert['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}
            
            Por favor, revisa el sistema inmediatamente.
            """
            
            msg.attach(MimeText(body, 'plain'))
            
            with smtplib.SMTP(smtp_config['server'], smtp_config['port']) as server:
                server.starttls()
                server.login(smtp_config['username'], smtp_config['password'])
                server.send_message(msg)
            
            logging.info(f"Alerta enviada por email: {alert['message']}")
            
        except Exception as e:
            logging.error(f"Error enviando alerta por email: {e}")
    
    def _cleanup_old_metrics(self):
        """Limpia métricas antiguas del historial"""
        cutoff_time = datetime.now() - timedelta(hours=24)  # Mantener 24 horas
        
        for metric_name in self.metrics_history:
            self.metrics_history[metric_name] = [
                m for m in self.metrics_history[metric_name]
                if m['timestamp'] > cutoff_time
            ]
    
    def get_current_metrics(self) -> Dict:
        """Obtiene las métricas actuales del sistema"""
        if not self.metrics_history:
            return {}
        
        current_metrics = {}
        for metric_name, history in self.metrics_history.items():
            if history:
                current_metrics[metric_name] = history[-1]['value']
        
        return current_metrics
    
    def get_metrics_history(self, metric_name: str, hours: int = 24) -> List[Dict]:
        """Obtiene el historial de una métrica específica"""
        if metric_name not in self.metrics_history:
            return []
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        return [
            m for m in self.metrics_history[metric_name]
            if m['timestamp'] > cutoff_time
        ]
    
    def get_active_alerts(self) -> List[Dict]:
        """Obtiene alertas activas no reconocidas"""
        return [alert for alert in self.alerts if not alert['acknowledged']]
    
    def acknowledge_alert(self, alert_index: int) -> bool:
        """Marca una alerta como reconocida"""
        try:
            if 0 <= alert_index < len(self.alerts):
                self.alerts[alert_index]['acknowledged'] = True
                return True
            return False
        except Exception as e:
            logging.error(f"Error reconociendo alerta: {e}")
            return False
    
    def get_system_stats(self) -> Dict:
        """Obtiene estadísticas completas del sistema"""
        current_metrics = self.get_current_metrics()
        active_alerts = self.get_active_alerts()
        
        return {
            'current_metrics': current_metrics,
            'active_alerts_count': len(active_alerts),
            'active_alerts': active_alerts,
            'monitoring_enabled': self.monitoring_enabled,
            'alert_thresholds': self.alert_thresholds,
            'metrics_history_size': {k: len(v) for k, v in self.metrics_history.items()}
        }