# Functionalbox — Mapa

React/Next fazem mapa bem: UI e filtros (skill, interesse, eventos perto) no Next + API. O mapa vem de um provider (Google Maps, Mapbox, Leaflet).

Distância / “perto de mim”: haversine ou PostGIS no backend, ou Distance Matrix do Google. Rotas: Directions API (Google ou Mapbox). O mapa desenha; o cálculo pesado de rota costuma ser o serviço externo.

## Custo

1. Link “Abrir no Google Maps” — grátis. Sem mapa embutido; o user sai da app.
2. Mapa embutido + marcadores — pago. Google Maps Platform (crédito mensal ~$200, depois por uso) ou Mapbox (créditos semelhantes). Leaflet + tiles OpenStreetMap fica muito mais barato, mas rotas/tráfego são mais pobres.
3. Rotas / Distance Matrix / Places — extras no Google/Mapbox, cobrados por pedido.

## MVP

Mapa embutido barato (Mapbox/Leaflet) + link “rota no Google” para o roteiro. Só ativa Directions/Distance Matrix quando o volume e a UX pedirem.

Flutter não é necessário para isso.
