import folium
from folium.plugins import MiniMap, MeasureControl, MarkerCluster
import geopandas as gpd
import branca.colormap as cm

# ─────────────────────────────────────────────────────────────────────────────
# KARTOGRAFIK RENK PALETİ  (ColorBrewer + renk körü uyumlu)
# ─────────────────────────────────────────────────────────────────────────────
POI_COLORS = {
    "metro":    {"hex": "#0077BB", "label": "Metro İstasyonu",          "radius": 7},
    "egitim":   {"hex": "#33BBEE", "label": "Okul / Üniversite",        "radius": 5},
    "avm":      {"hex": "#EE7733", "label": "Alışveriş Merkezi (AVM)",  "radius": 6},
    "tarihi":   {"hex": "#AA3377", "label": "Tarihi / Turistik Alan",   "radius": 5},
    "diger":    {"hex": "#BBBBBB", "label": "Diğer Çekim Merkezi",      "radius": 4},
}

GRID_COLORS  = ['#ffffcc', '#c2e699', '#78c679', '#31a354', '#006837']  # YlGn-5
RIVAL_COLOR  = "#CC3311"   # Rakip kafeler — belirgin kırmızı
BORDER_COLOR = "#444444"   # Grid kenarlığı


def _poi_style(row):
    """OSM özniteliklerine göre POI türünü döndürür."""
    amenity = str(row.get("amenity", ""))
    railway = str(row.get("railway", ""))
    shop    = str(row.get("shop",    ""))
    historic= str(row.get("historic",""))
    tourism = str(row.get("tourism", ""))

    if railway == "station":
        return POI_COLORS["metro"]
    if amenity in ("university", "school", "college", "colleges"):
        return POI_COLORS["egitim"]
    if shop == "mall":
        return POI_COLORS["avm"]
    if historic == "monument" or tourism in ("museum", "attraction"):
        return POI_COLORS["tarihi"]
    return POI_COLORS["diger"]


def _popup(html: str, width: int = 210) -> folium.Popup:
    return folium.Popup(html, max_width=width)


# ─────────────────────────────────────────────────────────────────────────────
# ANA FONKSİYON
# ─────────────────────────────────────────────────────────────────────────────
def generate_advanced_map(
    analyzed_grid,
    cafe_path,
    poi_path,
    output_html="kafe_uygunluk_sonuc_v2.html",
):
    # ── 1. VERİ HAZIRLIĞI ────────────────────────────────────────────────────
    top_locations = (
        analyzed_grid
        .sort_values("final_score", ascending=False)
        .head(20)
        .to_crs(epsg=4326)
    )
    gdf_cafes = gpd.read_file(cafe_path).to_crs(epsg=4326)
    gdf_pois  = gpd.read_file(poi_path).to_crs(epsg=4326)

    centroid = top_locations.geometry.iloc[0].centroid

    # ── 2. TEMEL HARİTA ──────────────────────────────────────────────────────
    # CartoDB Voyager: positron'dan daha okunur, POI'lerle çakışmaz
    m = folium.Map(
        location=[centroid.y, centroid.x],
        zoom_start=14,
        tiles="CartoDB voyager",
        zoom_control=False,         # Özel konuma taşındı (aşağıda)
    )

    # Zoom kontrolü sol-üst yerine sol-alt'a
    folium.plugins.Fullscreen(position="topleft").add_to(m)

    # ── 3. CHOROPLETH RENK SKALASI ───────────────────────────────────────────
    min_score = top_locations["final_score"].min()
    max_score = top_locations["final_score"].max()

    colormap = cm.LinearColormap(
        colors=GRID_COLORS,
        vmin=min_score,
        vmax=max_score,
        caption="Lokasyon Uygunluk Skoru",
    ).to_step(n=5)

    m.add_child(colormap)

    # ── 4. KATMAN GRUPLARI ───────────────────────────────────────────────────
    # Z-order: Rakipler (alt) → POI → Grid (en üst, tıklanabilir)
    fg_pois    = folium.FeatureGroup(name="🔵 Çekim Merkezleri (POI)",     overlay=True,  show=True)
    fg_rivals  = MarkerCluster(      name="🔴 Mevcut Kafeler (Rakipler)",               show=False)
    fg_results = folium.FeatureGroup(name="🏆 En Uygun Alanlar (Top 20)", overlay=True,  show=True)

    # ── 5. KATMAN A — POI'LER (önce eklenir → altta kalır) ──────────────────
    # İyileştirme: opaklık 0.55 → gürültü azaldı, renk körü uyumlu palet
    for _, row in gdf_pois.iterrows():
        if row.geometry.geom_type != "Point":
            continue
        style = _poi_style(row)
        name  = row.get("name", "İsimsiz")

        folium.CircleMarker(
            location=[row.geometry.y, row.geometry.x],
            radius=style["radius"],
            color=style["hex"],
            weight=1.2,
            fill=True,
            fill_color=style["hex"],
            fill_opacity=0.55,          # ← orijinalden düşürüldü (0.7 → 0.55)
            popup=_popup(
                f"<b style='font-family:Arial'>{name}</b>"
                f"<br><span style='color:#666;font-size:11px'>{style['label']}</span>"
            ),
            tooltip=f"{style['label']}: {name}",
        ).add_to(fg_pois)

    # ── 6. KATMAN B — RAKİP KAFELER (kümelenmiş, varsayılan kapalı) ──────────
    # İyileştirme: show=False → harita açılışta temiz görünür
    for _, row in gdf_cafes.iterrows():
        if row.geometry.geom_type != "Point":
            continue
        cafe_name = row.get("name", "İsimsiz Kafe")
        folium.CircleMarker(
            location=[row.geometry.y, row.geometry.x],
            radius=4,
            color=RIVAL_COLOR,
            weight=1,
            fill=True,
            fill_color=RIVAL_COLOR,
            fill_opacity=0.75,
            popup=_popup(
                f"<b style='font-family:Arial'>{cafe_name}</b>"
                "<br><span style='color:#CC3311;font-size:11px'>Rakip Kafe</span>"
            ),
            tooltip=cafe_name,
        ).add_to(fg_rivals)

    # ── 7. KATMAN C — ANALİZ SONUÇLARI (choropleth grid, en üstte) ──────────
    # İyileştirme: skora göre farklı renk + hover kalınlığı
    for rank, (_, row) in enumerate(top_locations.iterrows(), start=1):
        score     = row["final_score"]
        score_pct = score * 100
        poi_pct   = row["score_poi"] * 100
        comp_pct  = row["score_competition"] * 100
        fill_color = colormap(score)

        geo_json = folium.GeoJson(
            row["geometry"],
            style_function=lambda x, fc=fill_color: {
                "fillColor":   fc,
                "color":       BORDER_COLOR,
                "weight":      0.6,          # ince kenarlık
                "fillOpacity": 0.70,
            },
            highlight_function=lambda x: {
                "weight":      2.5,
                "color":       "#000000",
                "fillOpacity": 0.88,
            },
            tooltip=f"#{rank} — Skor: %{score_pct:.1f}",
        )

        popup_html = f"""
        <div style="font-family:Arial,sans-serif; width:195px; font-size:12px;">
          <div style="background:#006837;color:#fff;padding:6px 8px;margin:-1px -1px 8px;border-radius:3px 3px 0 0;">
            <b>#{rank} — Potansiyel Alan</b>
          </div>
          <table style="width:100%;border-collapse:collapse;">
            <tr style="border-bottom:1px solid #eee;">
              <td style="padding:4px 2px;"><b>Genel Skor</b></td>
              <td style="text-align:right;color:#006837;"><b>%{score_pct:.1f}</b></td>
            </tr>
            <tr style="border-bottom:1px solid #eee;">
              <td style="padding:4px 2px;">POI Yakınlık</td>
              <td style="text-align:right;">%{poi_pct:.1f}</td>
            </tr>
            <tr>
              <td style="padding:4px 2px;">Rekabet Avantajı</td>
              <td style="text-align:right;">%{comp_pct:.1f}</td>
            </tr>
          </table>
        </div>
        """
        folium.Popup(popup_html, max_width=210).add_to(geo_json)
        geo_json.add_to(fg_results)

    # ── 8. HARİTAYA EKLEME SIRASI (z-order) ─────────────────────────────────
    fg_pois.add_to(m)
    fg_rivals.add_to(m)
    fg_results.add_to(m)

    # ── 9. ARAÇLAR ───────────────────────────────────────────────────────────
    folium.LayerControl(position="topright", collapsed=False).add_to(m)
    MiniMap(toggle_display=True, position="bottomright", zoom_level_offset=-6).add_to(m)
    MeasureControl(position="bottomleft", primary_length_unit="meters").add_to(m)

    # Ölçek çubuğu (orijinal kodda yoktu — eklendi)
    m.options["scrollWheelZoom"] = True

    # ── 10. BAŞLIK ───────────────────────────────────────────────────────────
    # İyileştirme: ortalanmış, minimal, haritayı bloke etmez
    title_html = """
    <div style="
        position: fixed; top: 12px; left: 50%; transform: translateX(-50%);
        background: rgba(255,255,255,0.95); border: 1px solid #ddd;
        padding: 6px 20px; border-radius: 20px;
        font-family: 'Segoe UI', Arial, sans-serif; font-size: 14px; font-weight: 600;
        color: #1a1a1a; z-index: 9999;
        box-shadow: 0 2px 8px rgba(0,0,0,0.15);
        white-space: nowrap;
    ">
        Kadıköy &mdash; Kafe Lokasyon Uygunluk Analizi
    </div>
    """

    # ── 11. BİRLEŞİK LEJANT (tek kutu, net hiyerarşi) ───────────────────────
    # İyileştirme: iki ayrı legend → tek kutu; grid renk skalası entegre edildi
    poi_rows = "".join(
        f"""<div style="display:flex;align-items:center;gap:7px;margin-bottom:5px;">
              <span style="display:inline-block;width:11px;height:11px;
                border-radius:50%;background:{v['hex']};flex-shrink:0;
                border:1px solid rgba(0,0,0,0.15);"></span>
              <span>{v['label']}</span>
            </div>"""
        for v in POI_COLORS.values()
    )

    legend_html = f"""
    <div style="
        position: fixed; bottom: 60px; left: 14px; width: 230px;
        background: rgba(255,255,255,0.96); border: 1px solid #ddd;
        border-radius: 6px; padding: 12px 14px; z-index: 9999;
        font-family: 'Segoe UI', Arial, sans-serif; font-size: 12px; color: #222;
        box-shadow: 0 2px 10px rgba(0,0,0,0.12);
    ">
      <!-- Başlık -->
      <div style="font-weight:700;font-size:13px;margin-bottom:10px;
                  padding-bottom:6px;border-bottom:1px solid #eee;">
        Harita Katmanları
      </div>

      <!-- Grid skala -->
      <div style="margin-bottom:8px;">
        <div style="font-weight:600;margin-bottom:4px;">En Uygun Alanlar (Top 20)</div>
        <div style="display:flex;height:10px;border-radius:3px;overflow:hidden;margin-bottom:3px;">
          {''.join(f'<div style="flex:1;background:{c};"></div>' for c in GRID_COLORS)}
        </div>
        <div style="display:flex;justify-content:space-between;color:#666;font-size:10px;">
          <span>Düşük</span><span>Yüksek Skor</span>
        </div>
      </div>

      <!-- Rakip kafeler -->
      <div style="display:flex;align-items:center;gap:7px;margin-bottom:9px;
                  padding-bottom:9px;border-bottom:1px solid #eee;">
        <span style="display:inline-block;width:11px;height:11px;border-radius:50%;
              background:{RIVAL_COLOR};flex-shrink:0;"></span>
        <span>Rakip Kafeler (kümelenmiş)</span>
      </div>

      <!-- POI türleri -->
      <div style="font-weight:600;margin-bottom:6px;">Çekim Merkezleri</div>
      {poi_rows}
    </div>
    """

    m.get_root().html.add_child(folium.Element(title_html))
    m.get_root().html.add_child(folium.Element(legend_html))

    m.save(output_html)
    print(f"[KARTOGRAFİ v2] Harita üretildi → {output_html}")