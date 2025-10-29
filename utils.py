import uuid
import math

def gerar_qrcode():
    """Gera um código único para o QR Code"""
    return str(uuid.uuid4())

def calcular_distancia(lat1, lon1, lat2, lon2):
    """
    Calcula a distância em metros entre duas coordenadas usando a fórmula de Haversine
    
    Args:
        lat1, lon1: Latitude e longitude do ponto 1
        lat2, lon2: Latitude e longitude do ponto 2
    
    Returns:
        Distância em metros
    """
    # Raio da Terra em metros
    R = 6371000
    
    # Converter graus para radianos
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    # Fórmula de Haversine
    a = math.sin(delta_lat/2) ** 2 + \
        math.cos(lat1_rad) * math.cos(lat2_rad) * \
        math.sin(delta_lon/2) ** 2
    
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    distancia = R * c
    
    return distancia

def validar_localizacao(lat_aluno, lon_aluno, lat_faculdade, lon_faculdade, raio_metros):
    """
    Valida se a localização do aluno está dentro do raio da faculdade
    
    Args:
        lat_aluno, lon_aluno: Coordenadas do aluno
        lat_faculdade, lon_faculdade: Coordenadas da faculdade
        raio_metros: Raio de validação em metros
    
    Returns:
        True se o aluno está dentro do raio, False caso contrário
    """
    distancia = calcular_distancia(lat_aluno, lon_aluno, lat_faculdade, lon_faculdade)
    return distancia <= raio_metros
