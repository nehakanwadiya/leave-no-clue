"""Makes src/places.json, the list of places the extension knows. Run it only to refresh the list:

    uv run --with wordfreq python scripts/make_places.py cities5000.txt

cities5000.txt comes from https://download.geonames.org/export/dump/ (GeoNames, CC BY 4.0).
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

from wordfreq import zipf_frequency

HINDI = re.compile(r"^[\u0900-\u097F ]+$")
LATIN = re.compile(r"^[A-Za-z][A-Za-z .'-]+$")
# Everyday Hindi words in English letters that are also names of small towns.
HINDI_WORDS = set("""mera meri mere dahi bara bari badi bada kari rani lala raha rahi jali dari saha bhat koni kala kali bela mela khana pani
nari ghar baat raat din jaan jana aana gana mama nana dada chacha bali bhai beta beti dost kaam naam dukan bazar bagh mandi thana tehsil
kothi haveli chai roti dal sabzi khet gaon nagar puram shahar pura purana naya nayi mota moti chota choti aage piche upar niche
sona chandi hira raja maharaja baba guru chela shanti ananda prem kamal gulab sundar""".split())
# Names people use every day that the main list spells differently.
COMMON = """Delhi;New Delhi;Dilli;Bombay;Bangalore;Bengaluru;Blr;Calcutta;Madras;Gurgaon;Vizag;Trivandrum;Cochin;Pondicherry;Banaras;Benaras;Kashi
Baroda;Poona;Mysore;Mangalore;Allahabad;Noida;Greater Noida;Navi Mumbai;Ooty;Leh;Diu;Mhow;Simla;Cawnpore;Trichy;Calicut;Secunderabad;Hubli;Belgaum;NCR;Thrissur;Trichur;Panaji;Panjim;Kochi;Tirupati;Mussoorie;Nainital;Haridwar;Varanasi;Prayagraj;Pathankot;Tirupur;Zirakpur"""
STATES = """Andhra Pradesh;Arunachal Pradesh;Assam;Bihar;Chhattisgarh;Goa;Gujarat;Haryana;Himachal Pradesh;Himachal;Jharkhand;Karnataka;Kerala
Madhya Pradesh;Maharashtra;Manipur;Meghalaya;Mizoram;Nagaland;Odisha;Orissa;Punjab;Rajasthan;Sikkim;Tamil Nadu;Telangana;Tripura;Uttar Pradesh
Uttarakhand;West Bengal;Jammu;Kashmir;Ladakh;Puducherry;Chandigarh;Lakshadweep;बिहार;उत्तर प्रदेश;मध्य प्रदेश;राजस्थान;गुजरात;महाराष्ट्र;पंजाब;हरियाणा
झारखंड;छत्तीसगढ़;उत्तराखंड;हिमाचल;असम;ओडिशा;केरल;कर्नाटक;तेलंगाना;पश्चिम बंगाल;गोवा;दिल्ली;नई दिल्ली;मुंबई;नोएडा;गुड़गांव;बनारस"""


def plain(name):
    return unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()


# The 120 or so biggest cities in Hindi letters. GeoNames has only some of them.
IN_HINDI = """आगरा अजमेर अकोला अलीगढ़ अमरावती अमृतसर आसनसोल औरंगाबाद बरेली बेंगलुरु बैंगलोर बेलगाम भागलपुर भावनगर भिलाई भोपाल भुवनेश्वर बीकानेर बिलासपुर
बोकारो चंडीगढ़ चेन्नई कोयंबटूर कटक दरभंगा देहरादून धनबाद दुर्गापुर फरीदाबाद फ़रीदाबाद फिरोजाबाद गांधीनगर गया गाजियाबाद ग़ाज़ियाबाद गोरखपुर गुवाहाटी ग्वालियर
हरिद्वार हिसार हैदराबाद हुबली इंदौर इंफाल जबलपुर जयपुर जालंधर जम्मू जामनगर जमशेदपुर झांसी झाँसी जोधपुर कानपुर करनाल कोच्चि कोल्हापुर कोलकाता कोटा लखनऊ
लुधियाना मदुरै मंगलुरु मथुरा मेरठ मुरादाबाद मुजफ्फरपुर मुज़फ़्फ़रपुर मुजफ्फरनगर मैसूर नागपुर नासिक नांदेड़ पानीपत पटियाला पटना प्रयागराज इलाहाबाद पुणे पुरी रायपुर राजकोट
रांची राँची रतलाम रोहतक राउरकेला सहारनपुर सागर शिमला सिलीगुड़ी सोलापुर श्रीनगर सूरत ठाणे तिरुपति उदयपुर उज्जैन वडोदरा वाराणसी काशी विजयवाड़ा विशाखापत्तनम वृंदावन
ऋषिकेश अयोध्या छपरा आरा सीवान पूर्णिया सासाराम हाजीपुर हजारीबाग देवघर रीवा सतना कटनी खंडवा देवास मुंगेर बक्सर बलिया जौनपुर आजमगढ़ मऊ बस्ती गोंडा बहराइच
सीतापुर हरदोई रायबरेली सुल्तानपुर फतेहपुर बांदा इटावा मैनपुरी एटा हाथरस बुलंदशहर हापुड़ शामली भरतपुर अलवर सीकर चूरू पाली भीलवाड़ा चित्तौड़गढ़ कलकत्ता बंबई मद्रास""".split()
# Real Hindi words that a town shares its name with.
NOT_IN_HINDI = set("आरा पाली सागर बस्ती गया".split())


def everyday(name, language="en"):
    word = name.lower()
    return word in HINDI_WORDS or zipf_frequency(word, language) >= 3.3


def main(source):
    sure, capital = set(), set()  # "capital" names count only when typed with a capital letter
    for line in Path(source).read_text(encoding="utf-8").splitlines():
        cells = line.split("\t")
        name, others, country, people = plain(cells[2] or cells[1]), cells[3].split(","), cells[8], int(cells[14] or 0)
        if country != "IN" and people < 300_000:
            continue
        for o in (o.strip() for o in others if country == "IN" and HINDI.match(o)):
            if len(o) >= 4 and (people >= 300_000 or not everyday(o, "hi")):
                sure.add(o)
        if not LATIN.match(name) or len(name) < 4:
            continue
        big = people >= (300_000 if country == "IN" else 1_000_000)
        if everyday(name) and not big:
            continue
        (sure if big or (len(name) >= 6 and country == "IN") else capital).add(name.lower())
    for group in (COMMON, STATES):
        sure.update(n.strip().lower() for n in re.split(r"[;\n]", group) if n.strip())
    sure = (sure | set(IN_HINDI)) - NOT_IN_HINDI
    capital -= sure
    out = Path(__file__).parent.parent / "src" / "places.json"
    out.write_text(json.dumps({"sure": sorted(sure), "capital": sorted(capital)}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(len(sure), "sure,", len(capital), "only with a capital letter,", out.stat().st_size // 1024, "KB")


main(sys.argv[1])
