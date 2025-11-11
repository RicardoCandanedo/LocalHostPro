import socket
import threading
import time
import ssl
import logging
import uuid
from ...protocol.messages import TunnelProtocol, MessageType

class TunnelClient:
    def __init__(self, relay_host: str, relay_port: int, local_port: int, 
                 subdomain: str = None, secret: str = ""):
        self.relay_host = relay_host
        self.relay_port = relay_port
        self.local_port = local_port
        self.subdomain = subdomain or self._generate_subdomain()
        self.secret = secret
        self.protocol = TunnelProtocol()
        
        self.connected = False
        self.socket = None
        self.tunnel_id = None
        self.keep_alive_thread = None
        self.listener_thread = None
        
        self.request_callbacks = {}
        
        logging.info(f"TunnelClient inicializado: {self.subdomain} -> localhost:{local_port}")
    
    def _generate_subdomain(self) -> str:
        """Genera un subdominio único"""
        return f"{uuid.uuid4().hex[:8]}.localtunnel"
    
    def connect(self) -> bool:
        """Establece conexión con el servidor relay"""
        try:
            # Crear socket
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10.0)
            
            # Conectar al relay
            self.socket.connect((self.relay_host, self.relay_port))
            self.connected = True
            
            logging.info(f"Conectado al relay: {self.relay_host}:{self.relay_port}")
            
            # Realizar handshake
            if not self._perform_handshake():
                return False
            
            # Iniciar hilos
            self._start_threads()
            
            logging.info(f"Túnel establecido: {self.subdomain} -> localhost:{self.local_port}")
            return True
            
        except Exception as e:
            logging.error(f"Error conectando al relay: {e}")
            self.connected = False
            return False
    
    def _perform_handshake(self) -> bool:
        """Realiza handshake de autenticación con el relay"""
        try:
            # Enviar handshake
            handshake_msg = self.protocol.create_handshake(
                self.subdomain, self.local_port, self.secret
            )
            self.socket.send(handshake_msg)
            
            # Recibir respuesta
            response = self._receive_message()
            if not response:
                logging.error("No se recibió respuesta del handshake")
                return False
            
            msg_type, data = response
            
            if msg_type == MessageType.HANDSHAKE and data.get("status") == "success":
                self.tunnel_id = data.get("tunnel_id")
                public_url = data.get("public_url")
                logging.info(f"Handshake exitoso. Tunnel ID: {self.tunnel_id}")
                logging.info(f"URL pública: {public_url}")
                return True
            else:
                error_msg = data.get("message", "Error desconocido")
                logging.error(f"Handshake fallido: {error_msg}")
                return False
                
        except Exception as e:
            logging.error(f"Error en handshake: {e}")
            return False
    
    def _start_threads(self):
        """Inicia los hilos para manejar comunicación"""
        # Hilo para escuchar mensajes del relay
        self.listener_thread = threading.Thread(target=self._listen_relay)
        self.listener_thread.daemon = True
        self.listener_thread.start()
        
        # Hilo para keep-alive
        self.keep_alive_thread = threading.Thread(target=self._keep_alive_loop)
        self.keep_alive_thread.daemon = True
        self.keep_alive_thread.start()
    
    def _listen_relay(self):
        """Escucha mensajes entrantes del relay"""
        while self.connected:
            try:
                message = self._receive_message()
                if not message:
                    continue
                
                msg_type, data = message
                
                if msg_type == MessageType.HTTP_REQUEST:
                    self._handle_http_request(data)
                elif msg_type == MessageType.KEEP_ALIVE:
                    self._handle_keep_alive(data)
                elif msg_type == MessageType.ERROR:
                    self._handle_error(data)
                    
            except socket.timeout:
                continue
            except Exception as e:
                logging.error(f"Error en listen_relay: {e}")
                if self.connected:
                    self.connected = False
                break
        
        logging.info("Hilo listener terminado")
    
    def _receive_message(self) -> tuple:
        """Recibe un mensaje completo del socket"""
        try:
            # Recibir header (5 bytes)
            header = self._receive_all(5)
            if not header:
                return None, None
            
            msg_type_val, length = struct.unpack('!B I', header)
            
            # Recibir datos
            data_bytes = self._receive_all(length)
            if not data_bytes:
                return None, None
            
            # Decodificar mensaje
            data_dict = json.loads(data_bytes.decode('utf-8'))
            msg_type = MessageType(msg_type_val)
            
            return msg_type, data_dict
            
        except Exception as e:
            logging.error(f"Error recibiendo mensaje: {e}")
            return None, None
    
    def _receive_all(self, length: int) -> bytes:
        """Recibe exactamente la cantidad de bytes especificada"""
        data = b''
        while len(data) < length:
            chunk = self.socket.recv(length - len(data))
            if not chunk:
                return None
            data += chunk
        return data
    
    def _handle_http_request(self, request_data: dict):
        """Procesa un request HTTP entrante"""
        request_id = request_data.get("request_id")
        method = request_data.get("method", "GET")
        path = request_data.get("path", "/")
        headers = request_data.get("headers", {})
        body = request_data.get("body", "")
        
        logging.info(f"Request recibido: {method} {path} (ID: {request_id})")
        
        # Forward request al servidor local
        try:
            import http.client
            
            # Conectar al servidor local
            conn = http.client.HTTPConnection("localhost", self.local_port, timeout=30)
            
            # Enviar request
            conn.request(method, path, body, headers)
            
            # Obtener respuesta
            response = conn.getresponse()
            response_body = response.read().decode('utf-8')
            response_headers = dict(response.getheaders())
            
            # Enviar respuesta al relay
            response_msg = self.protocol.create_http_response(
                request_id, response.status, response_headers, response_body
            )
            self.socket.send(response_msg)
            
            logging.info(f"Request procesado: {response.status} (ID: {request_id})")
            
        except Exception as e:
            logging.error(f"Error procesando request {request_id}: {e}")
            # Enviar error al relay
            error_msg = self.protocol.create_error(
                "LOCAL_SERVER_ERROR", 
                f"No se pudo conectar al servidor local: {str(e)}"
            )
            self.socket.send(error_msg)
    
    def _handle_keep_alive(self, data: dict):
        """Maneja mensaje keep-alive"""
        # Simplemente loggear, no necesita respuesta
        if data.get("ping"):
            logging.debug("Keep-alive recibido")
    
    def _handle_error(self, data: dict):
        """Maneja mensaje de error"""
        error_code = data.get("error_code", "UNKNOWN")
        message = data.get("message", "Error desconocido")
        logging.error(f"Error del relay [{error_code}]: {message}")
    
    def _keep_alive_loop(self):
        """Envía mensajes keep-alive periódicamente"""
        while self.connected:
            try:
                time.sleep(30)  # Esperar 30 segundos
                if self.connected:
                    keep_alive_msg = self.protocol.create_keep_alive()
                    self.socket.send(keep_alive_msg)
                    logging.debug("Keep-alive enviado")
            except Exception as e:
                logging.error(f"Error enviando keep-alive: {e}")
                if self.connected:
                    self.connected = False
                break
        
        logging.info("Hilo keep-alive terminado")
    
    def disconnect(self):
        """Cierra la conexión del túnel"""
        self.connected = False
        
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        
        logging.info("Túnel desconectado")
    
    def is_connected(self) -> bool:
        """Verifica si el túnel está conectado"""
        return self.connected and self.socket is not None
    
    def get_public_url(self) -> str:
        """Obtiene la URL pública del túnel"""
        return f"https://{self.subdomain}"