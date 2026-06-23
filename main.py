import osmnx as ox
import geopandas as gpd
from src.data_fetcher import download_and_save_data
from src.processor import create_grid, calculate_suitability
from src.visualizer import generate_advanced_map

def main():
    place_name = "Kadikoy, Istanbul, Turkey"
    
    print("--- ADIM 1: Veri İndirme / Kontrol Aşaması ---")
    # Fonksiyondan dönen 3 değişkeni de (cafe, poi, walk) burada eksiksiz karşılıyoruz:
    cafe_path, poi_path, walk_path = download_and_save_data(place_name)
    
    print("\n--- ADIM 2: Analiz Alanı Sınırları Alınıyor ---")
    boundary_gdf = ox.geocode_to_gdf(place_name)
    
    print("\n--- ADIM 3: 100 Metrelik Grid Hücreleri Oluşturuluyor ---")
    grid = create_grid(boundary_gdf, grid_size=100)
    
    print("\n--- ADIM 4: Mesafe ve Uygunluk Analizi Hesaplanıyor ---")
    analyzed_grid = calculate_suitability(grid, poi_path, cafe_path)
    
    print("\n--- ADIM 5: Sonuçlar Haritaya Aktarılıyor ---")
    # Harita üretecine girdi katmanlarını eksiksiz gönderiyoruz
    generate_advanced_map(
        analyzed_grid=analyzed_grid, 
        cafe_path=cafe_path, 
        poi_path=poi_path, 
        output_html="kafe_uygunluk_sonuc.html"
    )
    
    print("\n[BAŞARILI] Tüm süreç tamamlandı!")

if __name__ == "__main__":
    main()