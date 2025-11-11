import socket
import threading
import time
import logging
import uuid
from collections import defaultdict
from ...protocol.messages import TunnelProtocol, MessageType

class RelayServer:
    def __init__(self, host: str = '0.0.0.0', port: int = 8080, 
                 http_port: int = 80, domain: str = "localtunnel.me"):
        self.host = host
        self.port = port
        self.http_port = http_port
        self.domain = domain
        
        self.protocol = TunnelProtocol()
        self.tunnels = {}  # tunnel_id -> (socket, subdomain, local_port)
        self.subdomain_map = {}  # subdomain -> tunnel_id
        self.http_requests = {}  # request_id -> (socket, timestamp)
        
        self.is_running = False
        self.socket = None
        self.http_socket = None
        
        self.cleanup_thread = None
        
        logging.info(f"RelayServer inicializado en {host}:{port}")
    
    def start(self) -> bool:
        """Inicia el servidor relay"""
        try:
            # Socket para túneles
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind((self.host, self.port))
            self.socket.listen(100)
            self.socket.settimeout(1.0)
            
            # Socket para HTTP público
            self.http_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.http_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.http_socket.bind((self.host, self.http_port))
            self.http_socket.listen(100)
            self.http_socket.settimeout(1.0)
            
            self.is_running = True
            
            # Iniciar hilos
            threading.Thread(target=self._accept_tunnel_connections, daemon=True).start()
            threading.Thread(target=self._accept_http_connections, daemon=True).start()
            threading.Thread(target=self._cleanup_loop, daemon=True).start()
            
            logging.info(f"Relay server ejecutándose en:")
            logging.info(f"  - Túneles: {self.host}:{self.port}")
            logging.info(f"  - HTTP: {self.host}:{self.http_port}")
            logging.info(f"  - Dominio: {self.domain}")
            
            return True
            
        except Exception as e:
            logging.error(f"Error iniciando relay server: {e}")
            return False
    
    def stop(self):
        """Detiene el servidor relay"""
        self.is_running = False
        
        if self.socket:
            self.socket.close()
        if self.http_socket:
            self.http_socket.close()
        
        # Cerrar todas las conexiones de túneles
        for tunnel_id, (tunnel_socket, _, _) in self.tunnels.items():
            try:
                tunnel_socket.close()
            except:
                pass
        
        self.tunnels.clear()
        self.subdomain_map.clear()
        self.http_requests.clear()
        
        logging.info("Relay server detenido")
    
    def _accept_tunnel_connections(self):
        """Acepta conexiones de clientes de túnel"""
        while self.is_running:
            try:
                client_socket, addr = self.socket.accept()
                logging.info(f"Nueva conexión túnel desde {addr}")
                
                # Manejar cliente en hilo separado
                threading.Thread(
                    target=self._handle_tunnel_client,
                    args=(client_socket, addr),
                    daemon=True
                ).start()
                
            except socket.timeout:
                continue
            except Exception as e:
                if self.is_running:
                    logging.error(f"Error aceptando conexión túnel: {e}")
    
    def _handle_tunnel_client(self, client_socket: socket.socket, addr: tuple):
        """Maneja un cliente de túnel específico"""
        tunnel_id = None
        subdomain = None
        
        try:
            client_socket.settimeout(1.0)
            
            while self.is_running:
                message = self._receive_message(client_socket)
                if not message:
                    continue
                
                msg_type, data = message
                
                if msg_type == MessageType.HANDSHAKE:
                    # Registrar nuevo túnel
                    tunnel_id, subdomain = self._register_tunnel(client_socket, data, addr)
                    if not tunnel_id:
                        break
                        
                elif msg_type == MessageType.HTTP_RESPONSE:
                    # Forwardear respuesta HTTP
                    self._forward_http_response(data)
                    
                elif msg_type == MessageType.KEEP_ALIVE:
                    # Responder keep-alive
                    response = self.protocol.create_keep_alive()
                    client_socket.send(response)
                    
        except Exception as e:
            logging.error(f"Error manejando cliente túnel: {e}")
        finally:
            if tunnel_id:
                self._unregister_tunnel(tunnel_id, subdomain)
            try:
                client_socket.close()
            except:
                pass
    
    def _register_tunnel(self, client_socket: socket.socket, data: dict, addr: tuple) -> tuple:
        """Registra un nuevo túnel"""
        try:
            subdomain = data.get("subdomain", "").lower().strip()
            local_port = data.get("local_port")
            secret = data.get("secret", "")
            
            # Validar datos
            if not subdomain or not local_port:
                error_msg = self.protocol.create_error(
                    "INVALID_DATA", "Subdomain y local_port son requeridos"
                )
                client_socket.send(error_msg)
                return None, None
            
            # Verificar si el subdominio ya está en uso
            if subdomain in self.subdomain_map:
                error_msg = self.protocol.create_error(
                    "SUBDOMAIN_IN_USE", f"El subdominio '{subdomain}' ya está en uso"
                )
                client_socket.send(error_msg)
                return None, None
            
            # Generar ID único
            tunnel_id = str(uuid.uuid4())
            public_url = f"https://{subdomain}.{self.domain}"
            
            # Registrar túnel
            self.tunnels[tunnel_id] = (client_socket, subdomain, local_port)
            self.subdomain_map[subdomain] = tunnel_id
            
            # Enviar confirmación
            response_data = {
                "status": "success",
                "tunnel_id": tunnel_id,
                "public_url": public_url,
                "message": "Túnel registrado exitosamente"
            }
            response_msg = self.protocol.encode_message(MessageType.HANDSHAKE, response_data)
            client_socket.send(response_msg)
            
            logging.info(f"Túnel registrado: {subdomain} -> {addr[0]}:{local_port} (ID: {tunnel_id})")
            
            return tunnel_id, subdomain
            
        except Exception as e:
            logging.error(f"Error registrando túnel: {e}")
            error_msg = self.protocol.create_error("REGISTRATION_ERROR", str(e))
            client_socket.send(error_msg)
            return None, None
    
    def _unregister_tunnel(self, tunnel_id: str, subdomain: str):
        """Elimina un túnel registrado"""
        if tunnel_id in self.tunnels:
            del self.tunnels[tunnel_id]
        if subdomain in self.subdomain_map:
            del self.subdomain_map[subdomain]
        
        logging.info(f"Túnel desconectado: {subdomain} (ID: {tunnel_id})")
    
    def _accept_http_connections(self):
        """Acepta conexiones HTTP de usuarios finales"""
        while self.is_running:
            try:
                client_socket, addr = self.http_socket.accept()
                
                # Manejar request en hilo separado
                threading.Thread(
                    target=self._handle_http_request,
                    args=(client_socket, addr),
                    daemon=True
                ).start()
                
            except socket.timeout:
                continue
            except Exception as e:
                if self.is_running:
                    logging.error(f"Error aceptando conexión HTTP: {e}")
    
    def _handle_http_request(self, client_socket: socket.socket, addr: tuple):
        """Maneja request HTTP de usuario final"""
        try:
            # Recibir datos
            data = client_socket.recv(8192).decode('utf-8')
            if not data:
                return
            
            # Parsear request básico
            lines = data.split('\r\n')
            if not lines:
                return
            
            # Obtener primera línea (método, path, versión)
            first_line = lines[0].split(' ')
            if len(first_line) < 2:
                return
            
            method = first_line[0]
            path = first_line[1]
            
            # Buscar host header
            host = None
            headers = {}
            body_start = data.find('\r\n\r\n')
            
            if body_start > 0:
                headers_text = data[:body_start]
                for line in headers_text.split('\r\n')[1:]:
                    if ': ' in line:
                        key, value = line.split(': ', 1)
                        headers[key] = value
                        if key.lower() == 'host':
                            host = value.split(':')[0]  # Remover puerto si existe
            
            if not host:
                # Enviar error si no hay host
                response = "HTTP/1.1 400 Bad Request\r\n\r\nHost header required"
                client_socket.send(response.encode('utf-8'))
                client_socket.close()
                return
            
            # Extraer subdominio del host
            subdomain = host.replace(f".{self.domain}", "").lower()
            
            # Buscar túnel por subdominio
            tunnel_id = self.subdomain_map.get(subdomain)
            if not tunnel_id or tunnel_id not in self.tunnels:
                # Túnel no encontrado
                response = f"HTTP/1.1 404 Not Found\r\n\r\nTunnel '{subdomain}' not found"
                client_socket.send(response.encode('utf-8'))
                client_socket.close()
                return
            
            # Obtener socket del túnel
            tunnel_socket, _, _ = self.tunnels[tunnel_id]
            
            # Generar ID único para el request
            request_id = str(uuid.uuid4())
            
            # Extraer body si existe
            body = ""
            if body_start > 0 and body_start + 4 < len(data):
                body = data[body_start + 4:]
            
            # Crear y enviar mensaje al túnel
            request_msg = self.protocol.create_http_request(
                request_id, method, path, headers, body
            )
            tunnel_socket.send(request_msg)
            
            # Guardar referencia para la respuesta
            self.http_requests[request_id] = (client_socket, time.time())
            
            logging.info(f"HTTP request forwardeado: {method} {path} -> {subdomain} (ID: {request_id})")
            
        except Exception as e:
            logging.error(f"Error manejando HTTP request: {e}")
            try:
                client_socket.close()
            except:
                pass
    
    def _forward_http_response(self, response_data: dict):
        """Forwardea respuesta HTTP al usuario final"""
        request_id = response_data.get("request_id")
        
        if request_id not in self.http_requests:
            logging.warning(f"Request ID no encontrado: {request_id}")
            return
        
        client_socket, timestamp = self.http_requests.pop(request_id)
        
        try:
            status_code = response_data.get("status_code", 500)
            headers = response_data.get("headers", {})
            body = response_data.get("body", "")
            
            # Construir respuesta HTTP
            response_line = f"HTTP/1.1 {status_code} OK\r\n"
            headers_text = "\r\n".join([f"{k}: {v}" for k, v in headers.items()])
            
            full_response = f"{response_line}{headers_text}\r\n\r\n{body}"
            client_socket.send(full_response.encode('utf-8'))
            client_socket.close()
            
            logging.info(f"HTTP response enviado: {status_code} (ID: {request_id})")
            
        except Exception as e:
            logging.error(f"Error forwardeando HTTP response: {e}")
            try:
                client_socket.close()
            except:
                pass
    
    def _receive_message(self, sock: socket.socket) -> tuple:
        """Recibe un mensaje completo del socket"""
        try:
            # Recibir header
            header = self._receive_all(sock, 5)
            if not header:
                return None, None
            
            msg_type_val, length = struct.unpack('!B I', header)
            
            # Recibir datos
            data_bytes = self._receive_all(sock, length)
            if not data_bytes:
                return None, None
            
            # Decodificar
            data_dict = json.loads(data_bytes.decode('utf-8'))
            msg_type = MessageType(msg_type_val)
            
            return msg_type, data_dict
            
        except Exception as e:
            logging.error(f"Error recibiendo mensaje: {e}")
            return None, None
    
    def _receive_all(self, sock: socket.socket, length: int) -> bytes:
        """Recibe exactamente la cantidad de bytes especificada"""
        data = b''
        while len(data) < length:
            try:
                chunk = sock.recv(length - len(data))
                if not chunk:
                    return None
                data += chunk
            except socket.timeout:
                continue
            except Exception as e:
                logging.error(f"Error recibiendo datos: {e}")
                return None
        return data
    
    def _cleanup_loop(self):
        """Limpia requests HTTP viejos periódicamente"""
        while self.is_running:
            try:
                current_time = time.time()
                expired_requests = []
                
                # Encontrar requests más viejos de 5 minutos
                for request_id, (_, timestamp) in self.http_requests.items():
                    if current_time - timestamp > 300:  # 5 minutos
                        expired_requests.append(request_id)
                
                # Limpiar requests expirados
                for request_id in expired_requests:
                    client_socket, _ = self.http_requests.pop(request_id, (None, None))
                    if client_socket:
                        try:
                            client_socket.close()
                        except:
                            pass
                    logging.info(f"Request expirado limpiado: {request_id}")
                
                time.sleep(60)  # Revisar cada minuto
                
            except Exception as e:
                logging.error(f"Error en cleanup loop: {e}")
                time.sleep(30)
    
    def get_tunnel_count(self) -> int:
        """Obtiene el número de túneles activos"""
        return len(self.tunnels)
    
    def get_active_subdomains(self) -> list:
        """Obtiene lista de subdominios activos"""
        return list(self.subdomain_map.keys())