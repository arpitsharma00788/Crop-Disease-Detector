KEYS = [("healthy", "healthy"), ("virus", "virus"), ("curl", "virus"), ("mosaic", "virus"),
        ("greening", "virus"), ("mite", "mite"), ("mildew", "mildew"), ("mold", "mildew"),
        ("rust", "rust"), ("scab", "rot"), ("rot", "rot"), ("scorch", "blight"),
        ("blight", "blight"), ("spot", "spot")]

INFO = {
 "healthy": {
  "en": {"type": "Healthy leaf", "symptoms": "No spots or damage. Leaf colour looks normal.", "cause": "No disease found.", "chemical": "No spray needed.", "organic": "Add compost or vermicompost regularly.", "prevention": "Water on time, use balanced fertilizer and check leaves every week."},
  "hi": {"type": "स्वस्थ पत्ता", "symptoms": "पत्ते पर कोई दाग या नुकसान नहीं है। रंग सामान्य है।", "cause": "कोई बीमारी नहीं मिली।", "chemical": "किसी दवा की जरूरत नहीं।", "organic": "नियमित रूप से कंपोस्ट या वर्मीकंपोस्ट डालें।", "prevention": "समय पर सिंचाई करें, संतुलित खाद दें और हर हफ्ते पत्ते जांचें।"}},
 "blight": {
  "en": {"type": "Blight (fungal or bacterial)", "symptoms": "Brown or dark patches that spread, often with yellow rings. Leaves dry and fall.", "cause": "Fungus that spreads in warm, humid weather and through infected soil or water splash.", "chemical": "Spray Mancozeb or Chlorothalonil as per label dose.", "organic": "Remove infected leaves. Spray neem oil or a copper-based spray.", "prevention": "Rotate crops, avoid overhead watering and keep plants well spaced."},
  "hi": {"type": "झुलसा रोग (ब्लाइट)", "symptoms": "पत्तों पर भूरे या काले धब्बे फैलते हैं, अक्सर पीले घेरे के साथ। पत्ते सूखकर गिर जाते हैं।", "cause": "गर्म और नम मौसम में फैलने वाली फफूंद, जो संक्रमित मिट्टी या पानी के छींटों से फैलती है।", "chemical": "लेबल की मात्रा के अनुसार मैन्कोज़ेब या क्लोरोथैलोनिल का छिड़काव करें।", "organic": "बीमार पत्ते हटा दें। नीम तेल या कॉपर आधारित स्प्रे करें।", "prevention": "फसल चक्र अपनाएं, ऊपर से सिंचाई न करें और पौधों के बीच दूरी रखें।"}},
 "spot": {
  "en": {"type": "Leaf spot (fungal or bacterial)", "symptoms": "Small round or angular spots, sometimes with a yellow edge. Spots join and leaves fall early.", "cause": "Fungi or bacteria that spread by rain splash, wet leaves and infected seed.", "chemical": "Copper oxychloride or Mancozeb spray as per label dose.", "organic": "Remove spotted leaves. Spray neem oil.", "prevention": "Use clean seed, avoid wetting leaves and keep the field free of fallen leaves."},
  "hi": {"type": "पत्ती धब्बा रोग", "symptoms": "छोटे गोल या कोणीय धब्बे, कभी-कभी पीले किनारे के साथ। धब्बे जुड़कर पत्ते जल्दी गिरा देते हैं।", "cause": "बारिश के छींटों, गीले पत्तों और संक्रमित बीज से फैलने वाली फफूंद या जीवाणु।", "chemical": "लेबल की मात्रा के अनुसार कॉपर ऑक्सीक्लोराइड या मैन्कोज़ेब का छिड़काव।", "organic": "दाग वाले पत्ते हटाएं। नीम तेल का छिड़काव करें।", "prevention": "साफ बीज लें, पत्ते गीले न करें और गिरे पत्तों से खेत साफ रखें।"}},
 "rust": {
  "en": {"type": "Rust (fungal)", "symptoms": "Orange, yellow or rust-coloured powdery pustules on leaves, mostly on the underside.", "cause": "Fungus spores carried by wind in cool, damp weather.", "chemical": "Propiconazole or Mancozeb spray as per label dose.", "organic": "Remove infected leaves. Spray neem oil or a sulphur-based spray.", "prevention": "Grow resistant varieties, keep good air flow and avoid late-evening watering."},
  "hi": {"type": "रतुआ रोग (रस्ट)", "symptoms": "पत्तों पर, खासकर नीचे की तरफ, नारंगी या जंग जैसे रंग के पाउडर जैसे दाने।", "cause": "ठंडे और नम मौसम में हवा से फैलने वाले फफूंद के बीजाणु।", "chemical": "लेबल की मात्रा के अनुसार प्रोपिकोनाज़ोल या मैन्कोज़ेब का छिड़काव।", "organic": "बीमार पत्ते हटाएं। नीम तेल या सल्फर आधारित स्प्रे करें।", "prevention": "प्रतिरोधी किस्में उगाएं, हवा का आवागमन बनाए रखें और शाम को देर से सिंचाई न करें।"}},
 "mildew": {
  "en": {"type": "Mold or mildew (fungal)", "symptoms": "White powdery coating or grey-olive mold on leaves. Leaves curl, turn yellow and dry.", "cause": "Fungus that grows in humid, poorly ventilated conditions.", "chemical": "Sulphur-based fungicide or Hexaconazole as per label dose.", "organic": "Spray diluted milk (1 part milk, 9 parts water) or neem oil.", "prevention": "Improve air flow, avoid crowding and reduce humidity."},
  "hi": {"type": "फफूंद / फफूंदी रोग", "symptoms": "पत्तों पर सफेद पाउडर जैसी परत या भूरी-हरी फफूंद। पत्ते मुड़कर पीले होकर सूख जाते हैं।", "cause": "नमी वाले और कम हवादार माहौल में बढ़ने वाली फफूंद।", "chemical": "लेबल की मात्रा के अनुसार सल्फर आधारित फफूंदनाशक या हेक्साकोनाज़ोल।", "organic": "पतला दूध (1 भाग दूध, 9 भाग पानी) या नीम तेल का छिड़काव करें।", "prevention": "हवा का आवागमन बढ़ाएं, पौधे घने न लगाएं और नमी कम रखें।"}},
 "rot": {
  "en": {"type": "Rot or scab (fungal)", "symptoms": "Dark, sunken or rough scabby patches. Affected parts turn soft or black.", "cause": "Fungi that survive on fallen leaves and fruit and spread in wet weather.", "chemical": "Carbendazim or a copper-based fungicide as per label dose.", "organic": "Remove and burn infected parts. Spray neem oil.", "prevention": "Clean up fallen leaves and fruit, prune for air flow and keep drainage proper."},
  "hi": {"type": "सड़न / स्कैब रोग", "symptoms": "गहरे, धंसे हुए या खुरदुरे धब्बे। प्रभावित हिस्से नरम या काले पड़ जाते हैं।", "cause": "गिरे पत्तों और फलों पर जीवित रहने वाली फफूंद, जो गीले मौसम में फैलती है।", "chemical": "लेबल की मात्रा के अनुसार कार्बेन्डाज़िम या कॉपर आधारित फफूंदनाशक।", "organic": "बीमार हिस्से हटाकर जला दें। नीम तेल का छिड़काव करें।", "prevention": "गिरे पत्ते-फल साफ करें, छंटाई करके हवा आने दें और जल निकासी ठीक रखें।"}},
 "virus": {
  "en": {"type": "Virus or systemic disease", "symptoms": "Yellowing, mosaic pattern, curled or stunted leaves and poor growth.", "cause": "Virus or bacteria spread by insects like whitefly, aphids or psyllids.", "chemical": "No cure for the disease. Control the insects with a recommended insecticide as per local advice.", "organic": "Remove and destroy infected plants. Use yellow sticky traps and neem oil.", "prevention": "Use healthy seedlings, control insects early and keep weeds away."},
  "hi": {"type": "वायरस / प्रणालीगत रोग", "symptoms": "पीलापन, मोज़ेक जैसा पैटर्न, मुड़े या छोटे पत्ते और कमजोर बढ़वार।", "cause": "सफेद मक्खी, माहू या सिल्लिड जैसे कीड़ों से फैलने वाला वायरस या जीवाणु।", "chemical": "रोग का इलाज नहीं है। स्थानीय सलाह के अनुसार सुझाए गए कीटनाशक से कीड़ों पर नियंत्रण करें।", "organic": "बीमार पौधे उखाड़कर नष्ट करें। पीले चिपचिपे जाल और नीम तेल का उपयोग करें।", "prevention": "स्वस्थ पौध लगाएं, कीड़ों पर शुरू में ही नियंत्रण करें और खरपतवार हटाएं।"}},
 "mite": {
  "en": {"type": "Spider mite attack", "symptoms": "Tiny yellow or white dots and fine webbing under leaves. Leaves turn bronze and dry.", "cause": "Tiny pests that multiply fast in hot, dry weather.", "chemical": "Abamectin or a recommended miticide as per label dose.", "organic": "Wash leaves with water. Spray neem oil or soap solution.", "prevention": "Keep plants well watered, avoid dust and check the underside of leaves often."},
  "hi": {"type": "मकड़ी (माइट) का प्रकोप", "symptoms": "पत्तों पर छोटे पीले या सफेद बिंदु, नीचे महीन जाला। पत्ते कांसे जैसे होकर सूख जाते हैं।", "cause": "छोटे कीट जो गर्म और सूखे मौसम में तेजी से बढ़ते हैं।", "chemical": "लेबल की मात्रा के अनुसार एबामेक्टिन या सुझाया गया माइटनाशक।", "organic": "पत्तों को पानी से धोएं। नीम तेल या साबुन के घोल का छिड़काव करें।", "prevention": "पौधों को पर्याप्त पानी दें, धूल से बचाएं और पत्तों के नीचे की तरफ अक्सर जांचें।"}},
}

DEFAULT = "spot"


def get_info(label):
    low = label.lower()
    for key, group in KEYS:
        if key in low:
            return INFO[group]
    return INFO[DEFAULT]
