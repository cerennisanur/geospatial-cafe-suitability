import geopandas as gpd
import numpy as np
from scipy.spatial import KDTree
from shapely.geometry import Polygon
import networkx as nx
import osmnx as ox

def create_grid(boundary_gdf, grid_size=100):
    # 1. Projeksiyonu dinamik yapalım (Hardcoded 32635 yerine OSMnx'in kendi projeksiyon aracını kullanalım)
    boundary_metric = ox.projection.project_gdf(boundary_gdf)
    utm_crs = boundary_metric.crs 
    
    xmin, ymin, xmax, ymax = boundary_metric.total_bounds
    
    x_coords = np.arange(xmin, xmax, grid_size)
    y_coords = np.arange(ymin, ymax, grid_size)
    
    polygons = [
        Polygon([(x, y), (x + grid_size, y), (x + grid_size, y + grid_size), (x, y + grid_size)])
        for x in x_coords for y in y_coords
    ]
    
    grid = gpd.GeoDataFrame({'geometry': polygons}, crs=utm_crs)
    
    # --- CBS STANDARDI: SPATIAL JOIN İLE FİLTRELEME ---
    # Gridin kopyasını alıp geometrisini merkez noktası yapıyoruz
    grid_centroids = grid.copy()
    grid_centroids['geometry'] = grid.geometry.centroid
    
    # Merkez noktası Kadıköy sınırının "içinde" olan indeksleri buluyoruz
    joined = gpd.sjoin(grid_centroids, boundary_metric, how='inner', predicate='within')
    
    # Sadece o indekslere sahip orijinal (kare) gridleri döndürüyoruz
    final_grid = grid.loc[joined.index].reset_index(drop=True)
    
    return final_grid
def calculate_suitability(grid, poi_path, cafe_path):
    target_crs = grid.crs
    gdf_pois = gpd.read_file(poi_path).to_crs(target_crs)
    gdf_cafes = gpd.read_file(cafe_path).to_crs(target_crs)
    
    grid_centers = np.array(list(zip(grid.geometry.centroid.x, grid.geometry.centroid.y)))
    
    # 1. POI'lere Olan Mesafe (KDTree)
    poi_centers = np.array(list(zip(gdf_pois.geometry.centroid.x, gdf_pois.geometry.centroid.y)))
    poi_tree = KDTree(poi_centers)
    poi_dist, _ = poi_tree.query(grid_centers)
    
    # 2. Rakip Kafelere Olan Mesafe (KDTree)
    cafe_centers = np.array(list(zip(gdf_cafes.geometry.centroid.x, gdf_cafes.geometry.centroid.y)))
    cafe_tree = KDTree(cafe_centers)
    cafe_dist, _ = cafe_tree.query(grid_centers)
    
    # --- NORMALİZASYON VE SKORLAMA ---
    # POI Skoru: Mesafe azaldıkça skor artmalı (Ters Orantı: 1 - norm)
    p_min, p_max = poi_dist.min(), poi_dist.max()
    grid['score_poi'] = 1 - ((poi_dist - p_min) / (p_max - p_min))
    
    # Rakip Skoru: Mesafe arttıkça skor artmalı (Doğru Orantı: norm)
    # Yani rakipten ne kadar uzaktaysak o kadar iyi!
    c_min, c_max = cafe_dist.min(), cafe_dist.max()
    grid['score_competition'] = (cafe_dist - c_min) / (c_max - c_min)
    
    # 3. NİHAİ SKOR HESABI (Ağırlıklı Formül)
    # %60 Çekim Merkezi Yakınlığı + %40 Rekabet Avantajı (Rakiplerden Uzaklık)
    grid['final_score'] = (grid['score_poi'] * 0.6) + (grid['score_competition'] * 0.4)
    
    return grid
def calculate_network_accessibility(grid, walk_graph_path, gdf_pois):
    # Yol ağını (graph) oku (gpkg yerine doğrudan graph olarak yüklemek daha iyidir, 
    # ama gpkg'den hatları okuduysan ox.graph_from_gdfs ile geri dönüştürebilirsin)
    # Kolaylık olsun diye OSMnx ile grafı hafızada tuttuğumuzu varsayalım:
    import pickle
    # (Eğer graph_from_place kullandıysan doğrudan o objeyi fonksiyona paslayabilirsin)
    
    # Grid merkezlerini ve POI'leri metre cinsinden CRS'e al
    grid_metric = grid.to_crs(epsg=32635)
    pois_metric = gdf_pois.to_crs(epsg=32635)
    
    # Grafı da metrik sisteme izdüşür (Mesafe hesabı için şart)
    graph_metric = ox.projection.project_graph(ox.graph_from_place("Kadikoy, Istanbul, Turkey", network_type="walk"))
    
    # Her grid karesi için en yakın yol düğümünü (node) bul
    grid_nodes = ox.distance.nearest_nodes(graph_metric, grid_metric.geometry.centroid.x, grid_metric.geometry.centroid.y)
    # POI'ler için en yakın yol düğümünü bul
    poi_nodes = ox.distance.nearest_nodes(graph_metric, pois_metric.geometry.centroid.x, pois_metric.geometry.centroid.y)
    
    network_scores = []
    
    # Her bir grid karesinin, en yakın POI düğümüne olan en kısa yol mesafesini hesapla
    for g_node in grid_nodes:
        min_dist = float('inf')
        for p_node in poi_nodes:
            try:
                # Dijkstra algoritması ile yol ağı üzerindeki en kısa mesafeyi bulur
                dist = nx.shortest_path_length(graph_metric, source=g_node, target=p_node, weight='length')
                if dist < min_dist:
                    min_dist = dist
            except nx.NetworkNoPath:
                continue
        network_scores.append(min_dist if min_dist != float('inf') else 9999)
        
    return network_scores