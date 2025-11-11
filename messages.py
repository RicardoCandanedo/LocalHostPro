import json
import struct
from enum import Enum

class MessageType(Enum):
    HANDSHAKE = 1
    HTTP_REQUEST = 2
    HTTP_RESPONSE = 3
    KEEP_ALIVE = 4
    AUTHENTICATION = 5
    TUNNEL_CREATE = 6
    TUNNEL_CLOSE = 7
    ERROR = 8

class TunnelProtocol:
    def __init__(self):
        self.version = "1.0"
    
    def encode_message(self, msg_type: MessageType, data: dict) -> bytes:
        """Codifica mensaje en formato binario"""
        json_data = json.dumps(data, ensure_ascii=False).encode('utf-8')
        header = struct.pack('!B I', msg_type.value, len(json_data))
        return header + json_data
    
    def decode_message(self, data: bytes) -> tuple:
        """Decodifica mensaje binario"""
        if len(data) < 5:
            return None, None
            
        try:
            header = data[:5]
            msg_type_val, length = struct.unpack('!B I', header)
            
            if len(data) < 5 + length:
                return None, None
                
            json_data = data[5:5+length]
            data_dict = json.loads(json_data.decode('utf-8'))
            msg_type = MessageType(msg_type_val)
            
            return msg_type, data_dict
        except Exception as e:
            print(f"Error decoding message: {e}")
            return None, None
    
    def create_handshake(self, subdomain: str, local_port: int, secret: str = "") -> bytes:
        """Crea mensaje de handshake"""
        data = {
            "version": self.version,
            "subdomain": subdomain,
            "local_port": local_port,
            "secret": secret,
            "action": "register"
        }
        return self.encode_message(MessageType.HANDSHAKE, data)
    
    def create_http_request(self, request_id: str, method: str, path: str, 
                          headers: dict, body: str = "") -> bytes:
        """Crea mensaje de request HTTP"""
        data = {
            "request_id": request_id,
            "method": method,
            "path": path,
            "headers": headers,
            "body": body
        }
        return self.encode_message(MessageType.HTTP_REQUEST, data)
    
    def create_http_response(self, request_id: str, status_code: int, 
                           headers: dict, body: str) -> bytes:
        """Crea mensaje de response HTTP"""
        data = {
            "request_id": request_id,
            "status_code": status_code,
            "headers": headers,
            "body": body
        }
        return self.encode_message(MessageType.HTTP_RESPONSE, data)
    
    def create_keep_alive(self) -> bytes:
        """Crea mensaje keep-alive"""
        return self.encode_message(MessageType.KEEP_ALIVE, {"ping": True})
    
    def create_error(self, error_code: str, message: str) -> bytes:
        """Crea mensaje de error"""
        data = {
            "error_code": error_code,
            "message": message
        }
        return self.encode_message(MessageType.ERROR, data)