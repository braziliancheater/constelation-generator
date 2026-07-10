import os
from datetime import datetime
import numpy as np

try:
    from zoneinfo import ZoneInfo
except ImportError:
    pass

from PIL import Image, ImageDraw, ImageFont

import matplotlib.pyplot as plt
from matplotlib import font_manager
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder
from skyfield.api import Star, wgs84, load
from skyfield.data import hipparcos

MONTHS = {
    1: 'JANUARY', 2: 'FEBRUARY', 3: 'MARCH', 4: 'APRIL',
    5: 'MAY', 6: 'JUNE', 7: 'JULY', 8: 'AUGUST',
    9: 'SEPTEMBER', 10: 'OCTOBER', 11: 'NOVEMBER', 12: 'DECEMBER'
}

def gerar_mapa_estelar_imagem(lat, lon, dt, output_path):
    print("Loading astronomy data...")
    ts = load.timescale()
    t = ts.from_datetime(dt)
    
    eph = load('de421.bsp')
    earth = eph['earth']
    
    with load.open(hipparcos.URL) as f:
        df = hipparcos.load_dataframe(f)
        
    # Filtrar estrelas brilhantes e remover dados inválidos (evita erros no numpy)
    df = df[df['magnitude'] <= 6.0]
    df = df.dropna(subset=['ra_degrees', 'dec_degrees', 'parallax_mas', 'ra_mas_per_year', 'dec_mas_per_year'])
    bright_stars = Star.from_dataframe(df)
    
    # Observador
    observer = earth + wgs84.latlon(lat, lon)
    astrometric = observer.at(t).observe(bright_stars)
    alt, az, distance = astrometric.apparent().altaz()
    
    # Pegar apenas estrelas acima do horizonte
    mask = alt.degrees > 0
    alt_deg = alt.degrees[mask]
    az_deg = az.degrees[mask]
    mags = df['magnitude'].values[mask]
    
    # Projeção Estereográfica (Zenite no centro)
    r = 90 - alt_deg
    theta = np.radians(az_deg)
    
    x = r * np.sin(theta)
    y = r * np.cos(theta)
    
    print("Rendering map...")
    # Plotar
    fig, ax = plt.subplots(figsize=(10, 10), facecolor='white')
    ax.set_aspect('equal')
    ax.axis('off')
    
    # Fundo azul do mapa
    cor_fundo_mapa = '#30455c'
    circle = plt.Circle((0, 0), 90, color=cor_fundo_mapa, zorder=0)
    ax.add_patch(circle)
    
    # Linhas de grade (Graticule)
    # Círculos de Altitude
    for alt_val in [15, 30, 45, 60, 75]:
        r_circ = 90 - alt_val
        circ = plt.Circle((0, 0), r_circ, color='white', fill=False, alpha=0.15, linestyle='-', linewidth=0.5)
        ax.add_patch(circ)
        
    # Linhas de Azimute
    for az_val in range(0, 360, 30):
        theta_val = np.radians(az_val)
        x_line = 90 * np.sin(theta_val)
        y_line = 90 * np.cos(theta_val)
        ax.plot([0, x_line], [0, y_line], color='white', alpha=0.15, linestyle='-', linewidth=0.5)
        
    # Borda externa do mapa
    boundary = plt.Circle((0, 0), 90, color='white', fill=False, linewidth=1.5)
    ax.add_patch(boundary)
    
    # Desenhar as estrelas
    # O tamanho varia com base na magnitude (mais brilhante = menor magnitude = maior tamanho)
    marker_size = (6.0 - mags + 1) ** 1.8
    ax.scatter(x, y, s=marker_size, color='white', alpha=0.9, zorder=2)
    
    ax.set_xlim(-92, 92)
    ax.set_ylim(-92, 92)
    
    plt.savefig(output_path, bbox_inches='tight', pad_inches=0.1, facecolor='white', transparent=False, dpi=300)
    plt.close()

def gerar_poster(cidade, data_hora_str):
    print(f"\nFinding coordinates for: {cidade}...")
    geolocator = Nominatim(user_agent="minimalist_starmap_gen")
    try:
        location = geolocator.geocode(cidade)
        if not location:
            print("Location not found.")
            return
    except Exception as e:
        print(f"Error while looking up the location: {e}")
        return

    lat = location.latitude
    lon = location.longitude
    print("Location found.")

    tf = TimezoneFinder()
    tz_str = tf.timezone_at(lng=lon, lat=lat)
    tz_str = tz_str or 'UTC'
    
    try:
        tz = ZoneInfo(tz_str)
    except NameError:
        print("Warning: timezone support may be limited on Python < 3.9.")
        tz = None

    try:
        dt = datetime.strptime(data_hora_str, "%Y-%m-%d %H:%M")
        if tz:
            dt = dt.replace(tzinfo=tz)
    except ValueError:
        print("Invalid date format. Use YYYY-MM-DD HH:MM.")
        return

    map_temp = "temp_starmap.png"
    gerar_mapa_estelar_imagem(lat, lon, dt, map_temp)
    
    print("Building poster...")
    poster_w = 2480
    poster_h = 3508
    poster = Image.new('RGB', (poster_w, poster_h), 'white')
    draw = ImageDraw.Draw(poster)
    
    margin = 100
    border_color = (48, 69, 92)
    draw.rectangle([margin, margin, poster_w - margin, poster_h - margin], outline=border_color, width=8)
    
    try:
        mapa_img = Image.open(map_temp).convert("RGBA")
        
        bg = Image.new("RGBA", mapa_img.size, (255, 255, 255, 255))
        map_final = Image.alpha_composite(bg, mapa_img)
        
        map_size = 2000
        # Corta bordas extras do matplotlib se houver
        bbox = mapa_img.getbbox()
        if bbox:
            map_final = map_final.crop(bbox)
        
        map_final = map_final.resize((map_size, map_size), Image.Resampling.LANCZOS)
        poster.paste(map_final, ((poster_w - map_size) // 2, margin + 80))
    except Exception as e:
        print(f"Error processing the map image: {e}")
        return
    
    try:
        font_path = font_manager.findfont("DejaVu Sans")
        font_titulo = ImageFont.truetype(font_path, 100)
        font_sub = ImageFont.truetype(font_path, 60)
        font_pequena = ImageFont.truetype(font_path, 40)
    except Exception:
        font_titulo = ImageFont.load_default()
        font_sub = font_titulo
        font_pequena = font_titulo
        
    def draw_text_center(text, y, font, color):
        bbox = draw.textbbox((0,0), text, font=font)
        text_w = bbox[2] - bbox[0]
        draw.text(((poster_w - text_w) // 2, y), text, font=font, fill=color)

    nome_cidade = cidade.split(',')[0].strip().upper()
    data_formatada = f"{dt.day} {MONTHS[dt.month]} {dt.year}"
    coord_texto = f"{abs(lat):.4f}° {'N' if lat >= 0 else 'S'} {abs(lon):.4f}° {'E' if lon >= 0 else 'W'}"
    
    text_y = poster_h - margin - 450
    draw_text_center("OUR SKY", text_y, font_titulo, border_color)
    draw_text_center(nome_cidade, text_y + 150, font_sub, border_color)
    draw_text_center(data_formatada, text_y + 250, font_pequena, border_color)
    draw_text_center(coord_texto, text_y + 320, font_pequena, border_color)
    
    nome_arquivo = f"Poster_{nome_cidade.replace(' ', '_')}.png"
    poster.save(nome_arquivo)
    
    try:
        os.remove(map_temp)
    except:
        pass
        
    print(f"\nDone.")
    print(f"Poster saved as: {nome_arquivo}")

if __name__ == "__main__":
    print("==========================================")
    print("         MINIMAL STAR MAP GENERATOR       ")
    print("==========================================")
    
    cidade_input = input("City (example: Rio de Janeiro): ")
    data_hora_input = input("Date and time (YYYY-MM-DD HH:MM, example: 2024-05-15 22:00): ")
    
    gerar_poster(cidade_input, data_hora_input)
