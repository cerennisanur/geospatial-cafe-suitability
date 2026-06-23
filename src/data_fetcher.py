import os
import osmnx as ox

def download_and_save_data(place_name, output_dir="data"):
    os.makedirs(output_dir, exist_ok=True)
    
    cafe_path = f"{output_dir}/cafes.gpkg"
    poi_path = f"{output_dir}/pois.gpkg"
    walk_path = f"{output_dir}/walk_network.gpkg"
    
    # 1. Kafeleri çek ve kaydet (Eğer dosya yoksa indirir, varsa pas geçer)
    if not os.path.exists(cafe_path):
        print("Mevcut kafeler indiriliyor...")
        gdf_cafes = ox.features_from_place(place_name, tags={"amenity": "cafe"})
        
        for col in gdf_cafes.columns:
            if gdf_cafes[col].apply(lambda x: isinstance(x, list)).any():
                gdf_cafes[col] = gdf_cafes[col].astype(str)
                
        gdf_cafes.to_file(cafe_path, driver="GPKG")
    else:
        print("Mevcut kafeler yerel diskte bulundu, indirme pas geçildi.")
    
    # 2. Çekim merkezlerini çek ve kaydet
    if not os.path.exists(poi_path):
        print("Çekim merkezleri (POI) indiriliyor...")
        poi_tags = {
            "railway": "station",
            "amenity": ["university", "school", "college", "place_of_worship"], # 'colleges' -> 'college' yapıldı
            "shop": ["mall", "department_store"],
            "historic": ["monument", "memorial", "castle"], # Genel 'building' kaldırıldı (isteğe bağlı)
            "tourism": ["attraction", "museum", "viewpoint", "hotel"]
        }
        gdf_pois = ox.features_from_place(place_name, tags=poi_tags)
        
        # Poligon verilerini merkez noktalarına (centroid) dönüştürüyoruz.
        # Geopandas uyarısını engellemek için centroid alırken geçici bir uyarı gelebilir, normaldir.
        gdf_pois['geometry'] = gdf_pois.geometry.centroid
        
        for col in gdf_pois.columns:
            if gdf_pois[col].apply(lambda x: isinstance(x, list)).any():
                gdf_pois[col] = gdf_pois[col].astype(str)
                
        gdf_pois.to_file(poi_path, driver="GPKG")
    else:
        print("Çekim merkezleri yerel diskte bulundu, indirme pas geçildi.")
    
    # 3. Yol Ağını çek ve kaydet
    if not os.path.exists(walk_path):
        print("Yaya yolları ağı indiriliyor...")
        graph = ox.graph_from_place(place_name, network_type="walk")
        gdf_edges = ox.graph_to_gdfs(graph, nodes=False)
        
        for col in gdf_edges.columns:
            if gdf_edges[col].apply(lambda x: isinstance(x, list)).any():
                gdf_edges[col] = gdf_edges[col].astype(str)
                
        gdf_edges.to_file(walk_path, driver="GPKG")
    else:
        print("Yaya yolları ağı yerel diskte bulundu, indirme pas geçildi.")
    
    print("\nTüm veriler kontrol edildi ve hazır!")
    
    # main.py için beklenen 3 dosya yolu dönülüyor
    return cafe_path, poi_path, walk_path