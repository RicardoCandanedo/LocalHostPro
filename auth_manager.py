import hashlib
import secrets
import time
import logging
from typing import Dict, Optional, Tuple
from ..utils.advanced_config import AdvancedConfigManager

class AuthManager:
    """Gestor de autenticación y seguridad"""
    
    def __init__(self, config_manager: AdvancedConfigManager):
        self.config_manager = config_manager
        self.sessions: Dict[str, dict] = {}
        self.failed_attempts: Dict[str, list] = {}
        
        logging.info("AuthManager inicializado")
    
    def _hash_password(self, password: str, salt: str = None) -> Tuple[str, str]:
        """Hashea una password con salt"""
        if salt is None:
            salt = secrets.token_hex(16)
        
        password_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000  # 100,000 iteraciones
        ).hex()
        
        return password_hash, salt
    
    def verify_password(self, password: str, stored_hash: str, salt: str) -> bool:
        """Verifica una password contra el hash almacenado"""
        try:
            password_hash, _ = self._hash_password(password, salt)
            return secrets.compare_digest(password_hash, stored_hash)
        except Exception as e:
            logging.error(f"Error verificando password: {e}")
            return False
    
    def is_authentication_enabled(self) -> bool:
        """Verifica si la autenticación está habilitada"""
        return self.config_manager.get('security.enable_authentication', False)
    
    def check_rate_limit(self, username: str, ip_address: str) -> bool:
        """Verifica si se ha excedido el límite de rate limiting"""
        if not self.config_manager.get('security.rate_limiting.enabled', True):
            return True
        
        key = f"{username}_{ip_address}"
        current_time = time.time()
        window = 60  # 1 minuto
        
        # Limpiar intentos antiguos
        if key in self.failed_attempts:
            self.failed_attempts[key] = [
                attempt_time for attempt_time in self.failed_attempts[key]
                if current_time - attempt_time < window
            ]
        
        # Verificar límite
        max_attempts = self.config_manager.get('security.rate_limiting.requests_per_minute', 60)
        attempts = self.failed_attempts.get(key, [])
        
        if len(attempts) >= max_attempts:
            logging.warning(f"Rate limit excedido para {username} desde {ip_address}")
            return False
        
        return True
    
    def record_failed_attempt(self, username: str, ip_address: str):
        """Registra un intento fallido"""
        key = f"{username}_{ip_address}"
        current_time = time.time()
        
        if key not in self.failed_attempts:
            self.failed_attempts[key] = []
        
        self.failed_attempts[key].append(current_time)
    
    def authenticate(self, username: str, password: str, ip_address: str = "unknown") -> Tuple[bool, Optional[str]]:
        """Autentica un usuario"""
        if not self.is_authentication_enabled():
            return True, "auth_disabled"
        
        # Verificar rate limiting
        if not self.check_rate_limit(username, ip_address):
            return False, "rate_limit_exceeded"
        
        # Obtener credenciales configuradas
        admin_user = self.config_manager.get('security.admin_username', 'admin')
        admin_password = self.config_manager.get('security.admin_password', 'admin123')
        secret_key = self.config_manager.get('security.secret_key', 'default-secret-key')
        
        # Usar la secret key como salt para mayor seguridad
        stored_hash, salt = self._hash_password(admin_password, secret_key[:32])
        
        if username == admin_user and self.verify_password(password, stored_hash, salt):
            # Generar token de sesión
            session_token = secrets.token_urlsafe(32)
            self.sessions[session_token] = {
                'username': username,
                'ip_address': ip_address,
                'created_at': time.time(),
                'last_activity': time.time()
            }
            
            logging.info(f"Autenticación exitosa para {username} desde {ip_address}")
            return True, session_token
        else:
            self.record_failed_attempt(username, ip_address)
            logging.warning(f"Autenticación fallida para {username} desde {ip_address}")
            return False, "invalid_credentials"
    
    def verify_session(self, session_token: str, ip_address: str = None) -> bool:
        """Verifica una sesión activa"""
        if not self.is_authentication_enabled():
            return True
        
        if session_token not in self.sessions:
            return False
        
        session = self.sessions[session_token]
        
        # Verificar IP si se proporciona
        if ip_address and session.get('ip_address') != ip_address:
            logging.warning(f"IP mismatch para sesión {session_token}")
            return False
        
        # Verificar expiración (8 horas)
        if time.time() - session['created_at'] > 8 * 3600:
            del self.sessions[session_token]
            return False
        
        # Actualizar última actividad
        session['last_activity'] = time.time()
        
        return True
    
    def get_session_user(self, session_token: str) -> Optional[str]:
        """Obtiene el usuario de una sesión"""
        if session_token in self.sessions:
            return self.sessions[session_token].get('username')
        return None
    
    def logout(self, session_token: str):
        """Cierra una sesión"""
        if session_token in self.sessions:
            username = self.sessions[session_token].get('username')
            del self.sessions[session_token]
            logging.info(f"Sesión cerrada para {username}")
    
    def cleanup_expired_sessions(self):
        """Limpia sesiones expiradas"""
        current_time = time.time()
        expired_tokens = []
        
        for token, session in self.sessions.items():
            # Sesión expirada después de 8 horas o inactividad de 1 hora
            if (current_time - session['created_at'] > 8 * 3600 or 
                current_time - session['last_activity'] > 3600):
                expired_tokens.append(token)
        
        for token in expired_tokens:
            del self.sessions[token]
        
        if expired_tokens:
            logging.info(f"Limpieza de sesiones: {len(expired_tokens)} sesiones expiradas removidas")