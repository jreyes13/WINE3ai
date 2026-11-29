#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WINE³ai — Iconic Producers & Reverse Flashcards Generator
=========================================================
Generador autónomo del 'Hall of Fame' Vitivinícola y Fichas de Estudio Avanzadas
utilizando exclusivamente modelos locales en LM Studio (0 tokens externos).

Procesa ~120 bodegas míticas mundiales generando:
  - Ficha técnica enciclopédica del productor, pago, cuvées y añadas históricas.
  - Flashcards inversas (Productor ↔ Gran Cru / Pago / Cuvée de culto).

Uso:
  python3 scripts/generate_iconic_producers.py --end 16:15
  python3 scripts/generate_iconic_producers.py --indefinite
  python3 scripts/generate_iconic_producers.py --hours 3
  python3 scripts/generate_iconic_producers.py --limit 5
"""

import os
import sys
import json
import time
import signal
import argparse
from datetime import datetime

# Rutas del proyecto
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GEN_DIR = os.path.join(BASE_DIR, "data", "generated")
LOG_DIR = os.path.join(BASE_DIR, "logs")
PRODUCERS_FILE = os.path.join(GEN_DIR, "iconic_producers.json")
FLASHCARDS_FILE = os.path.join(GEN_DIR, "iconic_study_cards.json")
PID_FILE = os.path.join(LOG_DIR, "producers.pid")

os.makedirs(GEN_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# Importar cliente LM Studio local
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
try:
    from lm_studio import query_lm
except ImportError:
    def query_lm(prompt, system_prompt=None, **kwargs):
        raise RuntimeError("No se pudo importar scripts/lm_studio.py")

STOP_REQUESTED = False

def handle_sigint(signum, frame):
    global STOP_REQUESTED
    print("\n[!] Solicitud de interrupción detectada. Guardando estado y saliendo de forma limpia...")
    STOP_REQUESTED = True

signal.signal(signal.SIGINT, handle_sigint)
signal.signal(signal.SIGTERM, handle_sigint)

# Roster Canónico de los ~120 Productores Legendarios del Mundo
CANONICAL_PRODUCERS = [
    # España - Ribera del Duero
    {"id": "vega_sicilia", "name": "Bodegas Vega Sicilia", "country": "España", "region": "Ribera del Duero", "village": "Valbuena de Duero"},
    {"id": "dominio_de_pingus", "name": "Dominio de Pingus", "country": "España", "region": "Ribera del Duero", "village": "Quintanilla de Onésimo"},
    {"id": "bodegas_pesquera", "name": "Bodegas Alejandro Fernández Tinto Pesquera", "country": "España", "region": "Ribera del Duero", "village": "Pesquera de Duero"},
    {"id": "bodegas_aalto", "name": "Aalto Bodegas y Viñedos", "country": "España", "region": "Ribera del Duero", "village": "Quintanilla de Arriba"},
    {"id": "pago_de_carraovejas", "name": "Pago de Carraovejas", "country": "España", "region": "Ribera del Duero", "village": "Peñafiel"},
    {"id": "hacienda_monasterio", "name": "Hacienda Monasterio", "country": "España", "region": "Ribera del Duero", "village": "Pesquera de Duero"},

    # España - Rioja
    {"id": "marques_de_murrieta", "name": "Marqués de Murrieta (Castillo Ygay)", "country": "España", "region": "Rioja", "village": "Logroño"},
    {"id": "la_rioja_alta", "name": "La Rioja Alta, S.A. (Gran Reserva 890 / 904)", "country": "España", "region": "Rioja", "village": "Haro"},
    {"id": "lopez_de_heredia", "name": "R. López de Heredia Viña Tondonia", "country": "España", "region": "Rioja", "village": "Haro"},
    {"id": "cvne_imperial", "name": "CVNE - Compañía Vitivinícola del Norte de España (Imperial)", "country": "España", "region": "Rioja", "village": "Haro"},
    {"id": "bodegas_muga", "name": "Bodegas Muga (Prado Enea / Aro)", "country": "España", "region": "Rioja", "village": "Haro"},
    {"id": "marques_de_riscal", "name": "Bodegas Herederos del Marqués de Riscal", "country": "España", "region": "Rioja", "village": "Elciego"},
    {"id": "bodega_contador", "name": "Bodega Contador (Benjamín Romeo)", "country": "España", "region": "Rioja", "village": "San Vicente de la Sonsierra"},
    {"id": "artadi", "name": "Artadi (Viña El Pisón)", "country": "España", "region": "Rioja Alavesa", "village": "Laguardia"},

    # España - Priorat, Montsant & Cataluña
    {"id": "alvaro_palacios", "name": "Álvaro Palacios (L'Ermita / Finca Dofí)", "country": "España", "region": "Priorat", "village": "Gratallops"},
    {"id": "clos_mogador", "name": "Clos Mogador (René Barbier)", "country": "España", "region": "Priorat", "village": "Gratallops"},
    {"id": "clos_erasmus", "name": "Clos Erasmus (Daphne Glorian)", "country": "España", "region": "Priorat", "village": "Gratallops"},
    {"id": "mas_doix", "name": "Mas Doix (Doix Costers de Vinyes Velles)", "country": "España", "region": "Priorat", "village": "Poboleda"},
    {"id": "espectacle_montsant", "name": "Espectacle del Montsant", "country": "España", "region": "Montsant", "village": "La Figuera"},
    {"id": "recaredo", "name": "Recaredo (Turó d'en Mota / Reserva Particular)", "country": "España", "region": "Corpinnat / Penedès", "village": "Sant Sadurní d'Anoia"},
    {"id": "gramona", "name": "Gramona (Celler Batlle / Enoteca)", "country": "España", "region": "Corpinnat / Penedès", "village": "Sant Sadurní d'Anoia"},

    # España - Jerez & Vinos Tradicionales
    {"id": "equipo_navazos", "name": "Equipo Navazos (La Bota de...)", "country": "España", "region": "Jerez-Xérès-Sherry", "village": "Sanlúcar / Jerez"},
    {"id": "valdespino", "name": "Valdespino (Macharnudo Alto / Inocente / Coliseo)", "country": "España", "region": "Jerez-Xérès-Sherry", "village": "Jerez de la Frontera"},
    {"id": "bodegas_tradicion", "name": "Bodegas Tradición (VORS)", "country": "España", "region": "Jerez-Xérès-Sherry", "village": "Jerez de la Frontera"},
    {"id": "bodegas_barbadillo", "name": "Bodegas Barbadillo (Reliquia / Solear)", "country": "España", "region": "Manzanilla de Sanlúcar", "village": "Sanlúcar de Barrameda"},

    # España - Galicia, Bierzo & Toro
    {"id": "descendientes_j_palacios", "name": "Descendientes de J. Palacios (La Faraona / Moncerbal)", "country": "España", "region": "Bierzo", "village": "Corullón"},
    {"id": "rafael_palacios", "name": "Rafael Palacios (As Sortes / Sorte O Soro)", "country": "España", "region": "Valdeorras", "village": "A Rúa"},
    {"id": "pazo_senorans", "name": "Pazo de Señorans (Selección de Añada)", "country": "España", "region": "Rías Baixas", "village": "Meis"},
    {"id": "gerardo_mendez", "name": "Gerardo Méndez / Do Ferreiro (Cepas Vellas)", "country": "España", "region": "Rías Baixas", "village": "Meaño"},
    {"id": "teso_la_monja", "name": "Teso La Monja (Teso La Monja / Victorino)", "country": "España", "region": "Toro", "village": "Valdefinjas"},

    # Francia - Burdeos (Rive Gauche Médoc / Graves / Sauternes)
    {"id": "chateau_margaux", "name": "Château Margaux", "country": "Francia", "region": "Bordeaux (Médoc)", "village": "Margaux"},
    {"id": "chateau_latour", "name": "Château Latour", "country": "Francia", "region": "Bordeaux (Médoc)", "village": "Pauillac"},
    {"id": "chateau_lafite_rothschild", "name": "Château Lafite Rothschild", "country": "Francia", "region": "Bordeaux (Médoc)", "village": "Pauillac"},
    {"id": "chateau_mouton_rothschild", "name": "Château Mouton Rothschild", "country": "Francia", "region": "Bordeaux (Médoc)", "village": "Pauillac"},
    {"id": "chateau_haut_brion", "name": "Château Haut-Brion", "country": "Francia", "region": "Bordeaux (Graves)", "village": "Pessac"},
    {"id": "chateau_leoville_las_cases", "name": "Château Léoville-Las Cases", "country": "Francia", "region": "Bordeaux (Médoc)", "village": "Saint-Julien"},
    {"id": "chateau_palmer", "name": "Château Palmer", "country": "Francia", "region": "Bordeaux (Médoc)", "village": "Margaux"},
    {"id": "chateau_cos_destournel", "name": "Château Cos d'Estournel", "country": "Francia", "region": "Bordeaux (Médoc)", "village": "Saint-Estèphe"},
    {"id": "chateau_montrose", "name": "Château Montrose", "country": "Francia", "region": "Bordeaux (Médoc)", "village": "Saint-Estèphe"},
    {"id": "chateau_pichon_longueville_comtesse", "name": "Château Pichon Longueville Comtesse de Lalande", "country": "Francia", "region": "Bordeaux (Médoc)", "village": "Pauillac"},
    {"id": "chateau_dyquem", "name": "Château d'Yquem", "country": "Francia", "region": "Bordeaux (Sauternes)", "village": "Sauternes"},

    # Francia - Burdeos (Rive Droite Saint-Émilion / Pomerol)
    {"id": "chateau_petrus", "name": "Château Pétrus", "country": "Francia", "region": "Bordeaux (Pomerol)", "village": "Pomerol"},
    {"id": "chateau_cheval_blanc", "name": "Château Cheval Blanc", "country": "Francia", "region": "Bordeaux (Saint-Émilion)", "village": "Saint-Émilion"},
    {"id": "chateau_ausone", "name": "Château Ausone", "country": "Francia", "region": "Bordeaux (Saint-Émilion)", "village": "Saint-Émilion"},
    {"id": "chateau_le_pin", "name": "Château Le Pin", "country": "Francia", "region": "Bordeaux (Pomerol)", "village": "Pomerol"},
    {"id": "chateau_lafleur", "name": "Château Lafleur", "country": "Francia", "region": "Bordeaux (Pomerol)", "village": "Pomerol"},
    {"id": "chateau_angelus", "name": "Château Angélus", "country": "Francia", "region": "Bordeaux (Saint-Émilion)", "village": "Saint-Émilion"},
    {"id": "chateau_pavie", "name": "Château Pavie", "country": "Francia", "region": "Bordeaux (Saint-Émilion)", "village": "Saint-Émilion"},

    # Francia - Borgoña (Côte de Nuits & Côte de Beaune)
    {"id": "domaine_de_la_romanee_conti", "name": "Domaine de la Romanée-Conti (DRC)", "country": "Francia", "region": "Bourgogne (Côte de Nuits)", "village": "Vosne-Romanée"},
    {"id": "domaine_leroy", "name": "Domaine Leroy", "country": "Francia", "region": "Bourgogne (Côte de Nuits)", "village": "Vosne-Romanée"},
    {"id": "domaine_armand_rousseau", "name": "Domaine Armand Rousseau", "country": "Francia", "region": "Bourgogne (Côte de Nuits)", "village": "Gevrey-Chambertin"},
    {"id": "domaine_georges_roumier", "name": "Domaine Georges Roumier", "country": "Francia", "region": "Bourgogne (Côte de Nuits)", "village": "Chambolle-Musigny"},
    {"id": "domaine_dujac", "name": "Domaine Dujac", "country": "Francia", "region": "Bourgogne (Côte de Nuits)", "village": "Morey-Saint-Denis"},
    {"id": "domaine_comte_georges_de_vogue", "name": "Domaine Comte Georges de Vogüé", "country": "Francia", "region": "Bourgogne (Côte de Nuits)", "village": "Chambolle-Musigny"},
    {"id": "domaine_leflaive", "name": "Domaine Leflaive", "country": "Francia", "region": "Bourgogne (Côte de Beaune)", "village": "Puligny-Montrachet"},
    {"id": "domaine_coche_dury", "name": "Domaine Coche-Dury", "country": "Francia", "region": "Bourgogne (Côte de Beaune)", "village": "Meursault"},
    {"id": "domaine_des_comtes_lafon", "name": "Domaine des Comtes Lafon", "country": "Francia", "region": "Bourgogne (Côte de Beaune)", "village": "Meursault"},
    {"id": "domaine_bonneau_du_martray", "name": "Domaine Bonneau du Martray", "country": "Francia", "region": "Bourgogne (Côte de Beaune)", "village": "Pernand-Vergelesses"},

    # Francia - Ródano, Champaña, Loira & Alsacia
    {"id": "jean_louis_chave", "name": "Domaine Jean-Louis Chave", "country": "Francia", "region": "Vallée du Rhône (Nord)", "village": "Mauves / Hermitage"},
    {"id": "chateau_de_beaucastel", "name": "Château de Beaucastel (Famille Perrin)", "country": "Francia", "region": "Vallée du Rhône (Sud)", "village": "Courthézon / Châteauneuf-du-Pape"},
    {"id": "chateau_rayas", "name": "Château Rayas (Emmanuel Reynaud)", "country": "Francia", "region": "Vallée du Rhône (Sud)", "village": "Châteauneuf-du-Pape"},
    {"id": "etienne_guigal", "name": "E. Guigal (La Mouline / La Landonne / La Turque)", "country": "Francia", "region": "Vallée du Rhône (Nord)", "village": "Ampuis / Côte-Rôtie"},
    {"id": "champagne_krug", "name": "Champagne Krug", "country": "Francia", "region": "Champagne", "village": "Reims"},
    {"id": "champagne_salon", "name": "Champagne Salon", "country": "Francia", "region": "Champagne (Côte des Blancs)", "village": "Le Mesnil-sur-Oger"},
    {"id": "champagne_louis_roederer", "name": "Louis Roederer (Cristal)", "country": "Francia", "region": "Champagne", "village": "Reims"},
    {"id": "champagne_jacques_selosse", "name": "Jacques Selosse (Anselme Selosse)", "country": "Francia", "region": "Champagne (Côte des Blancs)", "village": "Avize"},
    {"id": "didier_dagueneau", "name": "Domaine Didier Dagueneau (Silex / Pur Sang)", "country": "Francia", "region": "Vallée de la Loire", "village": "Saint-Andelain / Pouilly-Fumé"},
    {"id": "domaine_huet", "name": "Domaine Huet", "country": "Francia", "region": "Vallée de la Loire", "village": "Vouvray"},
    {"id": "trimbach", "name": "Maison Trimbach (Clos Ste Hune)", "country": "Francia", "region": "Alsace", "village": "Ribeauvillé"},

    # Italia - Piamonte & Toscana
    {"id": "giacomo_conterno", "name": "Giacomo Conterno (Barolo Monfortino)", "country": "Italia", "region": "Piemonte", "village": "Monforte d'Alba"},
    {"id": "bruno_giacosa", "name": "Bruno Giacosa (Asili / Santo Stefano / Falletto)", "country": "Italia", "region": "Piemonte", "village": "Neive / Serralunga d'Alba"},
    {"id": "angelo_gaja", "name": "Gaja (Barbaresco / Sperss / Sorì San Lorenzo)", "country": "Italia", "region": "Piemonte", "village": "Barbaresco"},
    {"id": "bartolo_mascarello", "name": "Bartolo Mascarello", "country": "Italia", "region": "Piemonte", "village": "Barolo"},
    {"id": "giuseppe_rinaldi", "name": "Giuseppe Rinaldi", "country": "Italia", "region": "Piemonte", "village": "Barolo"},
    {"id": "tenuta_san_guido", "name": "Tenuta San Guido (Sassicaia)", "country": "Italia", "region": "Toscana (Bolgheri)", "village": "Castagneto Carducci"},
    {"id": "tenuta_dell_ornellaia", "name": "Tenuta dell'Ornellaia (Masseto / Ornellaia)", "country": "Italia", "region": "Toscana (Bolgheri)", "village": "Bolgheri"},
    {"id": "antinori_tignanello", "name": "Marchesi Antinori (Tignanello / Solaia)", "country": "Italia", "region": "Toscana (Chianti Classico)", "village": "San Casciano in Val di Pesa"},
    {"id": "biondi_santi", "name": "Biondi-Santi - Tenuta Greppo (Brunello di Montalcino)", "country": "Italia", "region": "Toscana", "village": "Montalcino"},
    {"id": "soldera_case_basse", "name": "Soldera - Case Basse", "country": "Italia", "region": "Toscana", "village": "Montalcino"},
    {"id": "montevertine", "name": "Montevertine (Le Pergole Torte)", "country": "Italia", "region": "Toscana", "village": "Radda in Chianti"},

    # Italia - Véneto, Friuli & Sicilia
    {"id": "giuseppe_quintarelli", "name": "Giuseppe Quintarelli (Amarone della Valpolicella)", "country": "Italia", "region": "Veneto", "village": "Negrar"},
    {"id": "romano_dal_forno", "name": "Romano Dal Forno", "country": "Italia", "region": "Veneto", "village": "Illasi"},
    {"id": "josko_gravner", "name": "Josko Gravner (Ribolla Gialla Anfora)", "country": "Italia", "region": "Friuli-Venezia Giulia (Collio)", "village": "Oslavia"},
    {"id": "tenuta_delle_terre_nere", "name": "Tenuta delle Terre Nere (Marco de Grazia)", "country": "Italia", "region": "Sicilia (Etna)", "village": "Randazzo / Etna"},

    # Estados Unidos (Napa Valley & Sonoma & Oregon)
    {"id": "opus_one", "name": "Opus One Winery", "country": "Estados Unidos", "region": "California (Napa Valley)", "village": "Oakville"},
    {"id": "screaming_eagle", "name": "Screaming Eagle", "country": "Estados Unidos", "region": "California (Napa Valley)", "village": "Oakville"},
    {"id": "harlan_estate", "name": "Harlan Estate", "country": "Estados Unidos", "region": "California (Napa Valley)", "village": "Oakville"},
    {"id": "ridge_vineyards", "name": "Ridge Vineyards (Monte Bello)", "country": "Estados Unidos", "region": "California (Santa Cruz Mountains)", "village": "Cupertino"},
    {"id": "heitz_cellar", "name": "Heitz Cellar (Martha's Vineyard)", "country": "Estados Unidos", "region": "California (Napa Valley)", "village": "St. Helena"},
    {"id": "dominus_estate", "name": "Dominus Estate (Christian Moueix)", "country": "Estados Unidos", "region": "California (Napa Valley)", "village": "Yountville"},
    {"id": "colgin_cellars", "name": "Colgin Cellars (IX Estate)", "country": "Estados Unidos", "region": "California (Napa Valley)", "village": "Pritchard Hill"},
    {"id": "domaine_serene", "name": "Domaine Serene (Evenstad Reserve)", "country": "Estados Unidos", "region": "Oregon (Willamette Valley)", "village": "Dundee Hills"},

    # Australia & Nueva Zelanda
    {"id": "penfolds_grange", "name": "Penfolds (Grange / Bin 707)", "country": "Australia", "region": "South Australia (Barossa / Magill)", "village": "Barossa Valley"},
    {"id": "henschke", "name": "Henschke (Hill of Grace / Mount Edelstone)", "country": "Australia", "region": "South Australia (Eden Valley)", "village": "Keyneton"},
    {"id": "torbreck", "name": "Torbreck Vintners (RunRig / The Laird)", "country": "Australia", "region": "South Australia (Barossa Valley)", "village": "Marananga"},
    {"id": "cloudy_bay", "name": "Cloudy Bay Vineyards", "country": "Nueva Zelanda", "region": "Marlborough", "village": "Wairau Valley"},
    {"id": "felton_road", "name": "Felton Road (Block 3 / Block 5)", "country": "Nueva Zelanda", "region": "Central Otago", "village": "Bannockburn"},

    # Argentina & Chile
    {"id": "catena_zapata", "name": "Bodega Catena Zapata (Adrianna Vineyard)", "country": "Argentina", "region": "Mendoza (Uco Valley)", "village": "Gualtallary"},
    {"id": "bodega_noemia", "name": "Bodega Noemía de Patagonia", "country": "Argentina", "region": "Patagonia (Río Negro)", "village": "Valle Azul"},
    {"id": "cheval_des_andes", "name": "Cheval des Andes", "country": "Argentina", "region": "Mendoza", "village": "Las Compuertas"},
    {"id": "almaviva", "name": "Viña Almaviva (Rothschild & Concha y Toro)", "country": "Chile", "region": "Valle del Maipo", "village": "Puente Alto"},
    {"id": "vinedo_chadwick", "name": "Viñedo Chadwick", "country": "Chile", "region": "Valle del Maipo", "village": "Puente Alto"},
    {"id": "sena", "name": "Seña (Chadwick & Mondavi)", "country": "Chile", "region": "Valle de Aconcagua", "village": "Ocoa"},

    # Portugal, Alemania & Sudáfrica
    {"id": "quinta_do_noval", "name": "Quinta do Noval (Nacional Vintage Port)", "country": "Portugal", "region": "Douro / Porto", "village": "Pinhão"},
    {"id": "taylors_port", "name": "Taylor's Port (Vintage / Scion)", "country": "Portugal", "region": "Douro / Porto", "village": "Vila Nova de Gaia"},
    {"id": "casa_ferreirinha", "name": "Casa Ferreirinha (Barca Velha)", "country": "Portugal", "region": "Douro Superior", "village": "Vila Nova de Foz Côa"},
    {"id": "egon_muller", "name": "Weingut Egon Müller (Scharzhofberger Trockenbeerenauslese)", "country": "Alemania", "region": "Mosel (Saar)", "village": "Wiltingen"},
    {"id": "joh_jos_prum", "name": "Weingut Joh. Jos. Prüm (Wehlener Sonnenuhr)", "country": "Alemania", "region": "Mosel", "village": "Bernkastel-Kues"},
    {"id": "klaus_peter_keller", "name": "Weingut Keller (G-Max / Kirchspiel / Hubacker)", "country": "Alemania", "region": "Rheinhessen", "village": "Flörsheim-Dalsheim"},
    {"id": "klein_constantia", "name": "Klein Constantia (Vin de Constance)", "country": "Sudáfrica", "region": "Constantia", "village": "Cape Town"},
    {"id": "sadie_family", "name": "The Sadie Family Wines (Columella / Palladius)", "country": "Sudáfrica", "region": "Swartland", "village": "Malmesbury"},

    # Hungría (Tokaj), Austria, Líbano, Grecia & Suiza
    {"id": "szepsy", "name": "Szepsy (István Szepsy - Úrágya / Szent Tamás)", "country": "Hungría", "region": "Tokaj", "village": "Mád"},
    {"id": "royal_tokaji", "name": "The Royal Tokaji Wine Company (Mézes Mály / Nyulászó)", "country": "Hungría", "region": "Tokaj", "village": "Mád"},
    {"id": "disznoko", "name": "Disznókő (Tokaji Aszú & Eszencia)", "country": "Hungría", "region": "Tokaj", "village": "Mezőzombor"},
    {"id": "tokaj_oremus", "name": "Tokaj-Oremus (Bodegas Vega Sicilia)", "country": "Hungría", "region": "Tokaj", "village": "Tolcsva"},
    {"id": "fx_pichler", "name": "Weingut F.X. Pichler (Kellerberg / Unendlich)", "country": "Austria", "region": "Wachau", "village": "Oberloiben"},
    {"id": "brundlmayer", "name": "Weingut Bründlmayer (Zöbing Heiligenstein)", "country": "Austria", "region": "Kamptal", "village": "Langenlois"},
    {"id": "chateau_musar", "name": "Château Musar (Gaston Hochar)", "country": "Líbano", "region": "Bekaa Valley", "village": "Ghazir"},
    {"id": "domaine_sigalas", "name": "Domaine Sigalas (Kavalieros / Santorini Assyrtiko)", "country": "Grecia", "region": "Santorini", "village": "Oia"},
    {"id": "gantenbein", "name": "Weingut Gantenbein (Pinot Noir & Chardonnay)", "country": "Suiza", "region": "Graubünden (Bündner Herrschaft)", "village": "Fläsch"}
]

SYSTEM_PROMPT = """Eres el Maestro Sumiller y Director Técnico de WINE³ai.
Tu tarea es redactar una ficha enciclopédica rigurosa sobre una bodega mítica del mundo ('Hall of Fame') y generar dos tarjetas de estudio (flashcards) especializadas de nivel Master Sommelier.

Debes responder ÚNICAMENTE con un objeto JSON válido, sin bloques de código markdown envolventes, siguiendo estrictamente este esquema:
{
  "id": "identificador_unico",
  "name": "Nombre oficial de la bodega",
  "country": "País",
  "region": "Región vitícola",
  "subregion": "Subzona, pago o apelación específica",
  "village": "Municipio o comuna",
  "classification": "Clasificación oficial o rango histórico",
  "foundation_year": 1850,
  "founder_or_family": "Fundador o familia propietaria actual",
  "hectares": 50,
  "key_vineyards": ["Viñedo A", "Viñedo B"],
  "main_varieties": ["Uva 1", "Uva 2"],
  "signature_cuvees": [
    {"name": "Cuvée Icono", "style": "Descripción técnica concisa del estilo y crianza"}
  ],
  "viticulture_and_terroir": "Descripción detallada del tipo de suelo, microclima, altitud y manejo agronómico (biodinámica, densidad, selección masal).",
  "winemaking_philosophy": "Filosofía enológica: tinas de fermentación, roble utilizado (origen, edad, tostado), clarificación, filtrado.",
  "legendary_vintages": ["Añada 1", "Añada 2", "Añada 3"],
  "sommelier_tip": "Consejo profesional de servicio: temperatura, decantación y maridaje canónico.",
  "study_cards": [
    {
      "question": "Pregunta de alta precisión sobre terruño, pago o historia de la bodega",
      "answer": "Respuesta rigurosa y directa",
      "category": "iconic_producers",
      "difficulty": "advanced"
    },
    {
      "question": "Pregunta inversa o comparativa sobre cuvées míticas o composición varietal",
      "answer": "Respuesta rigurosa y directa",
      "category": "iconic_producers",
      "difficulty": "master"
    }
  ]
}"""

def load_existing():
    producers = {}
    cards = []
    if os.path.exists(PRODUCERS_FILE):
        try:
            with open(PRODUCERS_FILE, "r", encoding="utf-8") as f:
                producers = json.load(f)
        except Exception:
            pass
    if os.path.exists(FLASHCARDS_FILE):
        try:
            with open(FLASHCARDS_FILE, "r", encoding="utf-8") as f:
                cards = json.load(f)
        except Exception:
            pass
    return producers, cards

def save_data(producers, cards):
    with open(PRODUCERS_FILE, "w", encoding="utf-8") as f:
        json.dump(producers, f, indent=2, ensure_ascii=False)
    with open(FLASHCARDS_FILE, "w", encoding="utf-8") as f:
        json.dump(cards, f, indent=2, ensure_ascii=False)

def parse_end_time(time_str):
    now = datetime.now()
    parts = time_str.strip().split(":")
    target = now.replace(hour=int(parts[0]), minute=int(parts[1]), second=0, microsecond=0)
    if target <= now:
        # Pasa a la siguiente jornada (mañana)
        from datetime import timedelta
        target += timedelta(days=1)
    return target

def clean_json_response(raw_text):
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    try:
        return json.loads(cleaned)
    except Exception:
        pass

    import re
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except Exception:
            pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(cleaned[start:end+1])
        except Exception:
            pass
    return None

def main():
    parser = argparse.ArgumentParser(description="Generador de Productores Míticos con LM Studio")
    parser.add_argument("--indefinite", action="store_true", help="Ejecutar de forma continua")
    parser.add_argument("--end", type=str, help="Hora de parada (ej: 16:15 o 06:45)")
    parser.add_argument("--hours", type=float, help="Duración en horas")
    parser.add_argument("--limit", type=int, default=0, help="Límite máximo de productores a generar")
    args = parser.parse_args()

    # Guardar PID
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))

    end_time = None
    if args.end:
        end_time = parse_end_time(args.end)
        print(f"[*] Modo programado: La ejecución terminará a las {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    elif args.hours:
        from datetime import timedelta
        end_time = datetime.now() + timedelta(hours=args.hours)
        print(f"[*] Modo temporizado: La ejecución durará {args.hours}h (hasta {end_time.strftime('%H:%M:%S')})")
    elif args.indefinite:
        print("[*] Modo indefinido: La ejecución continuará hasta completar la cola o recibir señal de parada.")
    else:
        # Por defecto hasta las 16:15 si no se especifica
        end_time = parse_end_time("16:15")
        print(f"[*] Modo por defecto: Hasta las {end_time.strftime('%H:%M:%S')}")

    producers, cards = load_existing()
    existing_ids = set(producers.keys())

    pending = [p for p in CANONICAL_PRODUCERS if p["id"] not in existing_ids]
    print(f"\n======================================================================")
    print(f"👑 WINE³ai — Generador de Productores Míticos & Flashcards Avanzadas")
    print(f"======================================================================")
    print(f"  Total Productores Canónicos : {len(CANONICAL_PRODUCERS)}")
    print(f"  Ya Generados en Catálogo   : {len(existing_ids)}")
    print(f"  Pendientes por Procesar     : {len(pending)}")
    print(f"======================================================================\n")

    if not pending:
        print("✓ Todos los productores legendarios ya han sido generados al 100%.")
        if os.path.exists(PID_FILE):
            os.remove(PID_FILE)
        return

    processed_in_session = 0

    for idx, item in enumerate(pending, 1):
        if STOP_REQUESTED:
            print("\n[!] Proceso detenido por el usuario.")
            break

        if end_time and datetime.now() >= end_time:
            print(f"\n[!] Límite de tiempo alcanzado ({datetime.now().strftime('%H:%M:%S')}). Finalizando sesión...")
            break

        if args.limit > 0 and processed_in_session >= args.limit:
            print(f"\n[!] Límite de {args.limit} productores alcanzado. Finalizando sesión...")
            break

        p_id = item["id"]
        p_name = item["name"]
        p_country = item["country"]
        p_region = item["region"]
        p_village = item.get("village", "")

        print(f"[{idx}/{len(pending)}] Generando {p_name} ({p_region}, {p_country})...", end="", flush=True)

        user_prompt = f"""Genera la ficha técnica y flashcards especializadas para el siguiente productor icónico:
- Bodega: {p_name}
- País: {p_country}
- Región: {p_region}
- Municipio/Zona: {p_village}
- Identificador sugerido: {p_id}

Asegúrate de incluir datos verificables: viñedos míticos, composición de cuvées, filosofía enológica y añadas históricas sobresalientes."""

        start_t = time.time()
        try:
            raw_resp = query_lm(user_prompt, system_prompt=SYSTEM_PROMPT, max_tokens=6000, temperature=0.1)
            duration = round(time.time() - start_t, 1)

            data = clean_json_response(raw_resp)
            if not data or not isinstance(data, dict):
                print(f" [FALLO - Respuesta JSON inválida ({duration}s)]")
                continue

            # Validar y normalizar
            data["id"] = p_id
            data["updated_at"] = datetime.now().isoformat()
            new_cards = data.pop("study_cards", [])

            producers[p_id] = data

            # Agregar tarjetas
            for c in new_cards:
                c["producer_id"] = p_id
                c["producer_name"] = p_name
                c["created_at"] = datetime.now().isoformat()
                cards.append(c)

            save_data(producers, cards)
            processed_in_session += 1
            print(f" [✓ OK - {duration}s | +{len(new_cards)} flashcards]")

        except Exception as e:
            print(f" [ERROR: {e}]")
            time.sleep(2)

    if os.path.exists(PID_FILE):
        try:
            os.remove(PID_FILE)
        except Exception:
            pass

    print(f"\n======================================================================")
    print(f"  SESIÓN FINALIZADA. Procesados en esta tanda: {processed_in_session}")
    print(f"  Total Productores Almacenados: {len(producers)}")
    print(f"  Total Flashcards Generadas   : {len(cards)}")
    print(f"======================================================================\n")

if __name__ == "__main__":
    main()
