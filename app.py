from flask import Flask, render_template, request, jsonify
import requests
import json
from datetime import datetime

app = Flask(__name__)

# Configurações da API
API_BASE_URL = "https://fortnite-api.com/v2/cosmetics/br"
API_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/json'
}

# Cache para armazenar todas as skins
skins_cache = {
    'data': None,
    'timestamp': None
}

# Lista de tipos de cosméticos disponíveis
COSMETIC_TYPES = [
    {'value': 'outfit', 'display': '🎯 Skin'},
    {'value': 'backpack', 'display': '🎒 Mochila'},
    {'value': 'pickaxe', 'display': '⛏️ Picareta'},
    {'value': 'emote', 'display': '💃 Emote'},
    {'value': 'glider', 'display': '🪂 Planador'},
    {'value': 'wrap', 'display': '🎨 Envoltório'},
    {'value': 'music', 'display': '🎵 Música'},
    {'value': 'loading_screen', 'display': '🖼️ Tela de Carregamento'},
    {'value': 'contrail', 'display': '✨ Rastro'},
    {'value': 'spray', 'display': '🎨 Spray'},
    {'value': 'emoji', 'display': '😊 Emoji'},
    {'value': 'banner', 'display': '🚩 Banner'},
    {'value': 'pet', 'display': '🐶 Pet'}
]

# Lista de raridades disponíveis
RARITIES = [
    {'value': 'common', 'display': '⚪ Comum', 'color': '#b0b0b0'},
    {'value': 'uncommon', 'display': '🟢 Incomum', 'color': '#62c46c'},
    {'value': 'rare', 'display': '🔵 Raro', 'color': '#4b95f0'},
    {'value': 'epic', 'display': '🟣 Épico', 'color': '#bb4bf0'},
    {'value': 'legendary', 'display': '🟠 Lendário', 'color': '#f09b4b'},
    {'value': 'mythic', 'display': '🔴 Mítico', 'color': '#f04b4b'},
    {'value': 'slurp', 'display': '💧 Slurp', 'color': '#4bf0e8'},
    {'value': 'marvel', 'display': '🦸 Marvel', 'color': '#ed1d24'},
    {'value': 'star_wars', 'display': '⭐ Star Wars', 'color': '#ffe81f'},
    {'value': 'icon_series', 'display': '🎤 Icon Series', 'color': '#ffd700'}
]

def get_all_skins(force_refresh=False):
    """Busca TODAS as skins da API com cache"""
    global skins_cache
    
    from time import time
    current_time = time()
    
    if not force_refresh and skins_cache['data'] and skins_cache['timestamp'] and (current_time - skins_cache['timestamp']) < 300:
        print(f"✅ Usando cache com {len(skins_cache['data'])} skins")
        return skins_cache['data']
    
    try:
        print("🔄 Buscando TODAS as skins da API...")
        url = f"{API_BASE_URL}"
        
        response = requests.get(url, headers=API_HEADERS, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 200:
                all_skins = data.get('data', [])
                print(f"✅ Encontradas {len(all_skins)} skins no total")
                
                skins_cache['data'] = all_skins
                skins_cache['timestamp'] = current_time
                
                return all_skins
            else:
                print(f"❌ Erro na resposta: {data}")
                return []
        else:
            print(f"❌ Erro HTTP {response.status_code}")
            return []
            
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        return []

def filter_skins(skins, search_query='', cosmetic_type='', rarity='', sort_by='name'):
    """Aplica todos os filtros nas skins"""
    filtered = skins.copy()
    
    # Filtro por nome
    if search_query:
        search_lower = search_query.lower()
        filtered = [s for s in filtered if s.get('name') and search_lower in s.get('name', '').lower()]
    
    # Filtro por tipo
    if cosmetic_type and cosmetic_type != 'todos':
        filtered = [s for s in filtered if s.get('type', {}).get('value') == cosmetic_type]
    
    # Filtro por raridade
    if rarity and rarity != 'todas':
        filtered = [s for s in filtered if s.get('rarity', {}).get('value') == rarity]
    
    # Ordenação
    if sort_by == 'name':
        filtered.sort(key=lambda x: x.get('name', ''))
    elif sort_by == 'rarity':
        filtered.sort(key=lambda x: x.get('rarity', {}).get('displayValue', ''))
    elif sort_by == 'newest':
        filtered.sort(key=lambda x: x.get('added', ''), reverse=True)
    
    return filtered

def get_unique_values(skins, field):
    """Extrai valores únicos de um campo das skins"""
    values = set()
    for skin in skins:
        if field == 'type':
            value = skin.get('type', {}).get('value')
            if value:
                values.add(value)
        elif field == 'rarity':
            value = skin.get('rarity', {}).get('value')
            if value:
                values.add(value)
    return sorted(list(values))

@app.route('/')
def index():
    """Página principal com TODAS as skins e filtros"""
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('q', '').strip()
    cosmetic_type = request.args.get('type', '')
    rarity = request.args.get('rarity', '')
    sort_by = request.args.get('sort', 'name')
    
    per_page = 24
    error = None
    
    # Busca todas as skins
    all_skins = get_all_skins()
    
    if not all_skins:
        error = "Não foi possível carregar as skins. Tente novamente mais tarde."
        return render_template('index.html', 
                             skins=[], 
                             search_query=search_query,
                             cosmetic_type=cosmetic_type,
                             rarity=rarity,
                             sort_by=sort_by,
                             cosmetic_types=COSMETIC_TYPES,
                             rarities=RARITIES,
                             current_page=1,
                             total_pages=1,
                             error=error,
                             total_results=0)
    
    # Aplica os filtros
    filtered_skins = filter_skins(all_skins, search_query, cosmetic_type, rarity, sort_by)
    total_results = len(filtered_skins)
    
    # Calcula paginação
    total_pages = (total_results + per_page - 1) // per_page
    page = max(1, min(page, total_pages))
    
    start_idx = (page - 1) * per_page
    end_idx = min(start_idx + per_page, total_results)
    paginated_skins = filtered_skins[start_idx:end_idx]
    
    return render_template('index.html', 
                         skins=paginated_skins,
                         search_query=search_query,
                         cosmetic_type=cosmetic_type,
                         rarity=rarity,
                         sort_by=sort_by,
                         cosmetic_types=COSMETIC_TYPES,
                         rarities=RARITIES,
                         current_page=page,
                         total_pages=total_pages,
                         error=error,
                         total_results=total_results,
                         showing_start=start_idx + 1,
                         showing_end=end_idx)

@app.route('/skin/<path:skin_id>')
def skin_detail(skin_id):
    """Página de detalhe de uma skin específica"""
    print(f"📄 Acessando detalhe da skin: {skin_id}")
    
    if not skin_id:
        return render_template('index.html', 
                             error="ID da skin não fornecido", 
                             skins=[])
    
    all_skins = get_all_skins()
    
    if not all_skins:
        return render_template('index.html', 
                             error="Erro ao carregar skins", 
                             skins=[])
    
    skin = None
    for s in all_skins:
        if s.get('id') == skin_id:
            skin = s
            break
    
    if not skin:
        return render_template('index.html', 
                             error=f"Skin com ID '{skin_id}' não encontrada", 
                             skins=[])
    
    return render_template('skin_detail.html', 
                         skin=skin, 
                         raw_skin=skin)

@app.route('/api/skins')
def api_all_skins():
    """Endpoint API que retorna TODAS as skins em JSON"""
    all_skins = get_all_skins()
    return jsonify({
        'count': len(all_skins),
        'results': all_skins
    })

@app.route('/api/filter')
def api_filter():
    """Endpoint API para filtros"""
    search_query = request.args.get('q', '').strip()
    cosmetic_type = request.args.get('type', '')
    rarity = request.args.get('rarity', '')
    sort_by = request.args.get('sort', 'name')
    
    all_skins = get_all_skins()
    filtered = filter_skins(all_skins, search_query, cosmetic_type, rarity, sort_by)
    
    return jsonify({
        'count': len(filtered),
        'results': filtered
    })

@app.route('/refresh-cache')
def refresh_cache():
    """Força a atualização do cache"""
    all_skins = get_all_skins(force_refresh=True)
    return jsonify({
        'message': 'Cache atualizado',
        'count': len(all_skins)
    })

@app.errorhandler(404)
def page_not_found(e):
    return render_template('index.html', 
                         error="Página não encontrada", 
                         skins=[]), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('index.html', 
                         error=f"Erro interno do servidor: {str(e)}", 
                         skins=[]), 500

if __name__ == '__main__':
    print("=" * 50)
    print("🚀 Iniciando servidor Flask...")
    print("📡 API Base URL:", API_BASE_URL)
    print("🌐 Acesse: http://localhost:5000")
    print("🔄 A primeira carga pode demorar alguns segundos...")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)