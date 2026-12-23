"""
All-India State & City Bullion Regional Differential Catalogue.

In India, the national baseline bullion rate (published by IBJA / Mumbai bullion market,
excluding 3% GST and making charges) varies slightly across states and cities due to
local bullion association rates, logistics/insured transport, and regional market conventions.

All differentials below are expressed in INR:
  - gold_diff_10g: adjustment per 10 grams relative to the National IBJA Baseline
  - silver_diff_kg: adjustment per 1 kilogram relative to the National IBJA Baseline
"""

INDIA_STATE_CITY_RATES = [
    {
        "state": "All India (National)",
        "state_hi": "अखिल भारतीय (राष्ट्रीय)",
        "gold_diff_10g": 0,
        "silver_diff_kg": 0,
        "cities": [
            {"city": "National Benchmark (IBJA)", "city_hi": "राष्ट्रीय बेंचमार्क (IBJA)", "gold_diff_10g": 0, "silver_diff_kg": 0},
        ],
    },
    {
        "state": "Uttar Pradesh",
        "state_hi": "उत्तर प्रदेश",
        "gold_diff_10g": 150,
        "silver_diff_kg": 0,
        "cities": [
            {"city": "Lucknow", "city_hi": "लखनऊ", "gold_diff_10g": 150, "silver_diff_kg": 0},
            {"city": "Varanasi", "city_hi": "वाराणसी", "gold_diff_10g": 160, "silver_diff_kg": 100},
            {"city": "Ayodhya", "city_hi": "अयोध्या", "gold_diff_10g": 160, "silver_diff_kg": 100},
            {"city": "Kanpur", "city_hi": "कानपुर", "gold_diff_10g": 150, "silver_diff_kg": 0},
            {"city": "Agra", "city_hi": "आगरा", "gold_diff_10g": 140, "silver_diff_kg": 0},
            {"city": "Prayagraj", "city_hi": "प्रयागराज", "gold_diff_10g": 160, "silver_diff_kg": 100},
            {"city": "Gorakhpur", "city_hi": "गोरखपुर", "gold_diff_10g": 170, "silver_diff_kg": 150},
            {"city": "Noida", "city_hi": "नोएडा", "gold_diff_10g": 150, "silver_diff_kg": 0},
            {"city": "Ghaziabad", "city_hi": "गाज़ियाबाद", "gold_diff_10g": 150, "silver_diff_kg": 0},
            {"city": "Meerut", "city_hi": "मेरठ", "gold_diff_10g": 140, "silver_diff_kg": 0},
            {"city": "Bareilly", "city_hi": "बरेली", "gold_diff_10g": 160, "silver_diff_kg": 100},
            {"city": "Aligarh", "city_hi": "अलीगढ़", "gold_diff_10g": 150, "silver_diff_kg": 0},
            {"city": "Moradabad", "city_hi": "मुरादाबाद", "gold_diff_10g": 150, "silver_diff_kg": 0},
            {"city": "Jhansi", "city_hi": "झांसी", "gold_diff_10g": 160, "silver_diff_kg": 100},
        ],
    },
    {
        "state": "Delhi",
        "state_hi": "दिल्ली",
        "gold_diff_10g": 150,
        "silver_diff_kg": 0,
        "cities": [
            {"city": "New Delhi", "city_hi": "नई दिल्ली", "gold_diff_10g": 150, "silver_diff_kg": 0},
            {"city": "Chandni Chowk (Bullion)", "city_hi": "चांदनी चौक सर्राफा", "gold_diff_10g": 130, "silver_diff_kg": 0},
            {"city": "Karol Bagh", "city_hi": "करोल बाग", "gold_diff_10g": 150, "silver_diff_kg": 0},
        ],
    },
    {
        "state": "Maharashtra",
        "state_hi": "महाराष्ट्र",
        "gold_diff_10g": 0,
        "silver_diff_kg": 0,
        "cities": [
            {"city": "Mumbai", "city_hi": "मुंबई", "gold_diff_10g": 0, "silver_diff_kg": 0},
            {"city": "Zaveri Bazaar (Mumbai)", "city_hi": "झवेरी बाज़ार (मुंबई)", "gold_diff_10g": -30, "silver_diff_kg": -100},
            {"city": "Pune", "city_hi": "पुणे", "gold_diff_10g": 20, "silver_diff_kg": 0},
            {"city": "Nagpur", "city_hi": "नागपुर", "gold_diff_10g": 50, "silver_diff_kg": 100},
            {"city": "Nashik", "city_hi": "नाशिक", "gold_diff_10g": 30, "silver_diff_kg": 0},
            {"city": "Chhatrapati Sambhajinagar", "city_hi": "छत्रपति संभाजीनगर", "gold_diff_10g": 50, "silver_diff_kg": 100},
            {"city": "Kolhapur", "city_hi": "कोल्हापुर", "gold_diff_10g": 40, "silver_diff_kg": 0},
            {"city": "Solapur", "city_hi": "सोलापुर", "gold_diff_10g": 40, "silver_diff_kg": 0},
        ],
    },
    {
        "state": "Tamil Nadu",
        "state_hi": "तमिलनाडु",
        "gold_diff_10g": 20,
        "silver_diff_kg": 500,
        "cities": [
            {"city": "Chennai", "city_hi": "चेन्नई", "gold_diff_10g": 0, "silver_diff_kg": 500},
            {"city": "Coimbatore", "city_hi": "कोयंबटूर", "gold_diff_10g": 20, "silver_diff_kg": 500},
            {"city": "Madurai", "city_hi": "मदुरै", "gold_diff_10g": 30, "silver_diff_kg": 500},
            {"city": "Tiruchirappalli", "city_hi": "तिरुचिरापल्ली", "gold_diff_10g": 30, "silver_diff_kg": 500},
            {"city": "Salem", "city_hi": "सेलम", "gold_diff_10g": 30, "silver_diff_kg": 500},
            {"city": "Tirunelveli", "city_hi": "तिरुनेलवेली", "gold_diff_10g": 40, "silver_diff_kg": 500},
            {"city": "Vellore", "city_hi": "वेल्लोर", "gold_diff_10g": 20, "silver_diff_kg": 500},
        ],
    },
    {
        "state": "Karnataka",
        "state_hi": "कर्नाटक",
        "gold_diff_10g": 0,
        "silver_diff_kg": 0,
        "cities": [
            {"city": "Bengaluru", "city_hi": "बेंगलुरु", "gold_diff_10g": 0, "silver_diff_kg": 0},
            {"city": "Mysuru", "city_hi": "मैसूरु", "gold_diff_10g": 20, "silver_diff_kg": 0},
            {"city": "Mangaluru", "city_hi": "मंगलुरु", "gold_diff_10g": 20, "silver_diff_kg": 0},
            {"city": "Hubballi", "city_hi": "हुबली", "gold_diff_10g": 30, "silver_diff_kg": 100},
            {"city": "Belagavi", "city_hi": "बेलगावी", "gold_diff_10g": 30, "silver_diff_kg": 100},
        ],
    },
    {
        "state": "Gujarat",
        "state_hi": "गुजरात",
        "gold_diff_10g": 50,
        "silver_diff_kg": 0,
        "cities": [
            {"city": "Ahmedabad", "city_hi": "अहमदाबाद", "gold_diff_10g": 50, "silver_diff_kg": 0},
            {"city": "Surat", "city_hi": "सूरत", "gold_diff_10g": 50, "silver_diff_kg": 0},
            {"city": "Vadodara", "city_hi": "वडोदरा", "gold_diff_10g": 50, "silver_diff_kg": 0},
            {"city": "Rajkot", "city_hi": "राजकोट", "gold_diff_10g": 40, "silver_diff_kg": 0},
            {"city": "Bhavnagar", "city_hi": "भावनगर", "gold_diff_10g": 60, "silver_diff_kg": 0},
        ],
    },
    {
        "state": "West Bengal",
        "state_hi": "पश्चिम बंगाल",
        "gold_diff_10g": 0,
        "silver_diff_kg": 0,
        "cities": [
            {"city": "Kolkata", "city_hi": "कोलकाता", "gold_diff_10g": 0, "silver_diff_kg": 0},
            {"city": "Siliguri", "city_hi": "सिलीगुड़ी", "gold_diff_10g": 80, "silver_diff_kg": 200},
            {"city": "Durgapur", "city_hi": "दुर्गापुर", "gold_diff_10g": 40, "silver_diff_kg": 100},
            {"city": "Asansol", "city_hi": "आसनसोल", "gold_diff_10g": 40, "silver_diff_kg": 100},
            {"city": "Howrah", "city_hi": "हावड़ा", "gold_diff_10g": 0, "silver_diff_kg": 0},
        ],
    },
    {
        "state": "Telangana",
        "state_hi": "तेलंगाना",
        "gold_diff_10g": 0,
        "silver_diff_kg": 500,
        "cities": [
            {"city": "Hyderabad", "city_hi": "हैदराबाद", "gold_diff_10g": 0, "silver_diff_kg": 500},
            {"city": "Warangal", "city_hi": "वारंगल", "gold_diff_10g": 30, "silver_diff_kg": 500},
            {"city": "Nizamabad", "city_hi": "निज़ामाबाद", "gold_diff_10g": 40, "silver_diff_kg": 500},
            {"city": "Karimnagar", "city_hi": "करीमनगर", "gold_diff_10g": 40, "silver_diff_kg": 500},
        ],
    },
    {
        "state": "Andhra Pradesh",
        "state_hi": "आंध्र प्रदेश",
        "gold_diff_10g": 20,
        "silver_diff_kg": 500,
        "cities": [
            {"city": "Visakhapatnam", "city_hi": "विशाखापत्तनम", "gold_diff_10g": 20, "silver_diff_kg": 500},
            {"city": "Vijayawada", "city_hi": "विजयवाड़ा", "gold_diff_10g": 10, "silver_diff_kg": 500},
            {"city": "Tirupati", "city_hi": "तिरुपति", "gold_diff_10g": 20, "silver_diff_kg": 500},
            {"city": "Guntur", "city_hi": "गुंटूर", "gold_diff_10g": 20, "silver_diff_kg": 500},
            {"city": "Nellore", "city_hi": "नेल्लोर", "gold_diff_10g": 30, "silver_diff_kg": 500},
        ],
    },
    {
        "state": "Kerala",
        "state_hi": "केरल",
        "gold_diff_10g": 0,
        "silver_diff_kg": 500,
        "cities": [
            {"city": "Kochi", "city_hi": "कोच्चि", "gold_diff_10g": 0, "silver_diff_kg": 500},
            {"city": "Thiruvananthapuram", "city_hi": "तिरुवनंतपुरम", "gold_diff_10g": 0, "silver_diff_kg": 500},
            {"city": "Kozhikode", "city_hi": "कोझिकोड", "gold_diff_10g": 10, "silver_diff_kg": 500},
            {"city": "Thrissur", "city_hi": "त्रिशूर", "gold_diff_10g": 0, "silver_diff_kg": 500},
        ],
    },
    {
        "state": "Bihar",
        "state_hi": "बिहार",
        "gold_diff_10g": 160,
        "silver_diff_kg": 200,
        "cities": [
            {"city": "Patna", "city_hi": "पटना", "gold_diff_10g": 150, "silver_diff_kg": 200},
            {"city": "Gaya", "city_hi": "गया", "gold_diff_10g": 170, "silver_diff_kg": 200},
            {"city": "Muzaffarpur", "city_hi": "मुज़फ़्फ़रपुर", "gold_diff_10g": 170, "silver_diff_kg": 250},
            {"city": "Bhagalpur", "city_hi": "भागलपुर", "gold_diff_10g": 180, "silver_diff_kg": 250},
            {"city": "Darbhanga", "city_hi": "दरभंगा", "gold_diff_10g": 180, "silver_diff_kg": 250},
            {"city": "Purnia", "city_hi": "पूर्णिया", "gold_diff_10g": 180, "silver_diff_kg": 250},
        ],
    },
    {
        "state": "Rajasthan",
        "state_hi": "राजस्थान",
        "gold_diff_10g": 150,
        "silver_diff_kg": 100,
        "cities": [
            {"city": "Jaipur", "city_hi": "जयपुर", "gold_diff_10g": 150, "silver_diff_kg": 0},
            {"city": "Jodhpur", "city_hi": "जोधपुर", "gold_diff_10g": 160, "silver_diff_kg": 100},
            {"city": "Udaipur", "city_hi": "उदयपुर", "gold_diff_10g": 150, "silver_diff_kg": 100},
            {"city": "Kota", "city_hi": "कोटा", "gold_diff_10g": 160, "silver_diff_kg": 100},
            {"city": "Bikaner", "city_hi": "बीकानेर", "gold_diff_10g": 160, "silver_diff_kg": 100},
            {"city": "Ajmer", "city_hi": "अजमेर", "gold_diff_10g": 150, "silver_diff_kg": 100},
        ],
    },
    {
        "state": "Madhya Pradesh",
        "state_hi": "मध्य प्रदेश",
        "gold_diff_10g": 120,
        "silver_diff_kg": 100,
        "cities": [
            {"city": "Indore", "city_hi": "इंदौर", "gold_diff_10g": 100, "silver_diff_kg": 0},
            {"city": "Bhopal", "city_hi": "भोपाल", "gold_diff_10g": 120, "silver_diff_kg": 100},
            {"city": "Jabalpur", "city_hi": "जबलपुर", "gold_diff_10g": 140, "silver_diff_kg": 150},
            {"city": "Gwalior", "city_hi": "ग्वालियर", "gold_diff_10g": 140, "silver_diff_kg": 100},
            {"city": "Ujjain", "city_hi": "उज्जैन", "gold_diff_10g": 110, "silver_diff_kg": 50},
        ],
    },
    {
        "state": "Punjab",
        "state_hi": "पंजाब",
        "gold_diff_10g": 160,
        "silver_diff_kg": 100,
        "cities": [
            {"city": "Amritsar", "city_hi": "अमृतसर", "gold_diff_10g": 160, "silver_diff_kg": 100},
            {"city": "Ludhiana", "city_hi": "लुधियाना", "gold_diff_10g": 150, "silver_diff_kg": 100},
            {"city": "Jalandhar", "city_hi": "जालंधर", "gold_diff_10g": 160, "silver_diff_kg": 100},
            {"city": "Patiala", "city_hi": "पटियाला", "gold_diff_10g": 160, "silver_diff_kg": 100},
        ],
    },
    {
        "state": "Haryana",
        "state_hi": "हरियाणा",
        "gold_diff_10g": 150,
        "silver_diff_kg": 0,
        "cities": [
            {"city": "Gurugram", "city_hi": "गुरुग्राम", "gold_diff_10g": 150, "silver_diff_kg": 0},
            {"city": "Faridabad", "city_hi": "फरीदाबाद", "gold_diff_10g": 150, "silver_diff_kg": 0},
            {"city": "Panipat", "city_hi": "पानीपत", "gold_diff_10g": 160, "silver_diff_kg": 50},
            {"city": "Ambala", "city_hi": "अंबाला", "gold_diff_10g": 160, "silver_diff_kg": 50},
            {"city": "Hisar", "city_hi": "हिसार", "gold_diff_10g": 160, "silver_diff_kg": 100},
        ],
    },
    {
        "state": "Odisha",
        "state_hi": "ओडिशा",
        "gold_diff_10g": 50,
        "silver_diff_kg": 300,
        "cities": [
            {"city": "Bhubaneswar", "city_hi": "भुवनेश्वर", "gold_diff_10g": 40, "silver_diff_kg": 300},
            {"city": "Cuttack", "city_hi": "कटक", "gold_diff_10g": 40, "silver_diff_kg": 300},
            {"city": "Rourkela", "city_hi": "राउरकेला", "gold_diff_10g": 70, "silver_diff_kg": 350},
            {"city": "Sambalpur", "city_hi": "संबलपुर", "gold_diff_10g": 70, "silver_diff_kg": 350},
        ],
    },
    {
        "state": "Jharkhand",
        "state_hi": "झारखंड",
        "gold_diff_10g": 140,
        "silver_diff_kg": 200,
        "cities": [
            {"city": "Ranchi", "city_hi": "रांची", "gold_diff_10g": 140, "silver_diff_kg": 200},
            {"city": "Jamshedpur", "city_hi": "जमशेदपुर", "gold_diff_10g": 120, "silver_diff_kg": 150},
            {"city": "Dhanbad", "city_hi": "धनबाद", "gold_diff_10g": 140, "silver_diff_kg": 200},
            {"city": "Bokaro", "city_hi": "बोकारो", "gold_diff_10g": 150, "silver_diff_kg": 200},
        ],
    },
    {
        "state": "Chhattisgarh",
        "state_hi": "छत्तीसगढ़",
        "gold_diff_10g": 120,
        "silver_diff_kg": 150,
        "cities": [
            {"city": "Raipur", "city_hi": "रायपुर", "gold_diff_10g": 110, "silver_diff_kg": 150},
            {"city": "Bhilai", "city_hi": "भिलाई", "gold_diff_10g": 120, "silver_diff_kg": 150},
            {"city": "Bilaspur", "city_hi": "बिलासपुर", "gold_diff_10g": 130, "silver_diff_kg": 200},
        ],
    },
    {
        "state": "Assam",
        "state_hi": "असम",
        "gold_diff_10g": 180,
        "silver_diff_kg": 300,
        "cities": [
            {"city": "Guwahati", "city_hi": "गुवाहाटी", "gold_diff_10g": 170, "silver_diff_kg": 300},
            {"city": "Dibrugarh", "city_hi": "डिब्रूगढ़", "gold_diff_10g": 200, "silver_diff_kg": 350},
            {"city": "Silchar", "city_hi": "सिलचर", "gold_diff_10g": 200, "silver_diff_kg": 350},
        ],
    },
    {
        "state": "Uttarakhand",
        "state_hi": "उत्तराखंड",
        "gold_diff_10g": 160,
        "silver_diff_kg": 100,
        "cities": [
            {"city": "Dehradun", "city_hi": "देहरादून", "gold_diff_10g": 160, "silver_diff_kg": 100},
            {"city": "Haridwar", "city_hi": "हरिद्वार", "gold_diff_10g": 160, "silver_diff_kg": 100},
            {"city": "Haldwani", "city_hi": "हल्द्वानी", "gold_diff_10g": 170, "silver_diff_kg": 150},
        ],
    },
    {
        "state": "Himachal Pradesh",
        "state_hi": "हिमाचल प्रदेश",
        "gold_diff_10g": 180,
        "silver_diff_kg": 150,
        "cities": [
            {"city": "Shimla", "city_hi": "शिमला", "gold_diff_10g": 180, "silver_diff_kg": 150},
            {"city": "Dharamshala", "city_hi": "धर्मशाला", "gold_diff_10g": 190, "silver_diff_kg": 200},
            {"city": "Solan", "city_hi": "सोलन", "gold_diff_10g": 170, "silver_diff_kg": 150},
        ],
    },
    {
        "state": "Jammu & Kashmir",
        "state_hi": "जम्मू और कश्मीर",
        "gold_diff_10g": 190,
        "silver_diff_kg": 200,
        "cities": [
            {"city": "Jammu", "city_hi": "जम्मू", "gold_diff_10g": 180, "silver_diff_kg": 200},
            {"city": "Srinagar", "city_hi": "श्रीनगर", "gold_diff_10g": 210, "silver_diff_kg": 250},
        ],
    },
    {
        "state": "Goa",
        "state_hi": "गोवा",
        "gold_diff_10g": 40,
        "silver_diff_kg": 100,
        "cities": [
            {"city": "Panaji", "city_hi": "पणजी", "gold_diff_10g": 40, "silver_diff_kg": 100},
            {"city": "Margao", "city_hi": "मडगांव", "gold_diff_10g": 40, "silver_diff_kg": 100},
        ],
    },
    {
        "state": "Chandigarh",
        "state_hi": "चंडीगढ़",
        "gold_diff_10g": 150,
        "silver_diff_kg": 50,
        "cities": [
            {"city": "Chandigarh", "city_hi": "चंडीगढ़", "gold_diff_10g": 150, "silver_diff_kg": 50},
        ],
    },
    {
        "state": "Puducherry",
        "state_hi": "पुदुच्चेरी",
        "gold_diff_10g": 20,
        "silver_diff_kg": 500,
        "cities": [
            {"city": "Puducherry", "city_hi": "पुदुच्चेरी", "gold_diff_10g": 20, "silver_diff_kg": 500},
        ],
    },
    {
        "state": "Tripura",
        "state_hi": "त्रिपुरा",
        "gold_diff_10g": 210,
        "silver_diff_kg": 400,
        "cities": [{"city": "Agartala", "city_hi": "अगरतला", "gold_diff_10g": 210, "silver_diff_kg": 400}],
    },
    {
        "state": "Meghalaya",
        "state_hi": "मेघालय",
        "gold_diff_10g": 210,
        "silver_diff_kg": 400,
        "cities": [{"city": "Shillong", "city_hi": "शिलांग", "gold_diff_10g": 210, "silver_diff_kg": 400}],
    },
    {
        "state": "Manipur",
        "state_hi": "मणिपुर",
        "gold_diff_10g": 230,
        "silver_diff_kg": 450,
        "cities": [{"city": "Imphal", "city_hi": "इम्फाल", "gold_diff_10g": 230, "silver_diff_kg": 450}],
    },
    {
        "state": "Nagaland",
        "state_hi": "नागालैंड",
        "gold_diff_10g": 220,
        "silver_diff_kg": 450,
        "cities": [{"city": "Dimapur", "city_hi": "दीमापुर", "gold_diff_10g": 220, "silver_diff_kg": 450}],
    },
    {
        "state": "Mizoram",
        "state_hi": "मिज़ोरम",
        "gold_diff_10g": 230,
        "silver_diff_kg": 450,
        "cities": [{"city": "Aizawl", "city_hi": "आइज़ोल", "gold_diff_10g": 230, "silver_diff_kg": 450}],
    },
    {
        "state": "Arunachal Pradesh",
        "state_hi": "अरुणाचल प्रदेश",
        "gold_diff_10g": 220,
        "silver_diff_kg": 400,
        "cities": [{"city": "Itanagar", "city_hi": "ईटानगर", "gold_diff_10g": 220, "silver_diff_kg": 400}],
    },
    {
        "state": "Sikkim",
        "state_hi": "सिक्किम",
        "gold_diff_10g": 190,
        "silver_diff_kg": 350,
        "cities": [{"city": "Gangtok", "city_hi": "गंगटोक", "gold_diff_10g": 190, "silver_diff_kg": 350}],
    },
    {
        "state": "Ladakh",
        "state_hi": "लद्दाख",
        "gold_diff_10g": 240,
        "silver_diff_kg": 400,
        "cities": [{"city": "Leh", "city_hi": "लेह", "gold_diff_10g": 240, "silver_diff_kg": 400}],
    },
    {
        "state": "Andaman & Nicobar Islands",
        "state_hi": "अंडमान और निकोबार",
        "gold_diff_10g": 220,
        "silver_diff_kg": 500,
        "cities": [{"city": "Port Blair", "city_hi": "पोर्ट ब्लेयर", "gold_diff_10g": 220, "silver_diff_kg": 500}],
    },
    {
        "state": "Dadra & Nagar Haveli and Daman & Diu",
        "state_hi": "दादरा व नगर हवेली और दमन व दीव",
        "gold_diff_10g": 50,
        "silver_diff_kg": 0,
        "cities": [{"city": "Daman", "city_hi": "दमन", "gold_diff_10g": 50, "silver_diff_kg": 0}],
    },
    {
        "state": "Lakshadweep",
        "state_hi": "लक्षद्वीप",
        "gold_diff_10g": 150,
        "silver_diff_kg": 600,
        "cities": [{"city": "Kavaratti", "city_hi": "कवरत्ती", "gold_diff_10g": 150, "silver_diff_kg": 600}],
    },
]

POPULAR_CITIES = [
    {"state": "All India (National)", "city": "National Benchmark (IBJA)"},
    {"state": "Delhi", "city": "New Delhi"},
    {"state": "Maharashtra", "city": "Mumbai"},
    {"state": "Tamil Nadu", "city": "Chennai"},
    {"state": "West Bengal", "city": "Kolkata"},
    {"state": "Karnataka", "city": "Bengaluru"},
    {"state": "Telangana", "city": "Hyderabad"},
    {"state": "Uttar Pradesh", "city": "Lucknow"},
    {"state": "Uttar Pradesh", "city": "Varanasi"},
    {"state": "Uttar Pradesh", "city": "Ayodhya"},
    {"state": "Gujarat", "city": "Ahmedabad"},
    {"state": "Bihar", "city": "Patna"},
    {"state": "Rajasthan", "city": "Jaipur"},
    {"state": "Kerala", "city": "Kochi"},
]


def resolve_location_differential(state: str | None, city: str | None) -> dict:
    """
    Resolve gold (per 10g) and silver (per kg) regional differentials for a given
    Indian state and/or city. Defaults to National IBJA Baseline (0, 0).
    """
    st_norm = (state or "").strip().lower()
    ct_norm = (city or "").strip().lower()

    if not st_norm and not ct_norm:
        return {
            "state": "All India (National)",
            "city": "National Benchmark (IBJA)",
            "label": "India (National Benchmark)",
            "gold_diff_10g": 0,
            "silver_diff_kg": 0,
            "is_regional": False,
        }

    # Try matching city first across all states (or within matched state)
    for st_entry in INDIA_STATE_CITY_RATES:
        state_match = st_norm and st_entry["state"].lower() == st_norm
        if ct_norm:
            for c_entry in st_entry["cities"]:
                if c_entry["city"].lower() == ct_norm and (not st_norm or state_match or st_norm == "all india (national)"):
                    is_nat = st_entry["state"] == "All India (National)"
                    return {
                        "state": st_entry["state"],
                        "city": c_entry["city"],
                        "label": "India (National Benchmark)" if is_nat else f"{c_entry['city']}, {st_entry['state']}",
                        "gold_diff_10g": c_entry["gold_diff_10g"],
                        "silver_diff_kg": c_entry["silver_diff_kg"],
                        "is_regional": not is_nat,
                    }

    # Fallback: match state-level differential
    for st_entry in INDIA_STATE_CITY_RATES:
        if st_entry["state"].lower() == st_norm:
            is_nat = st_entry["state"] == "All India (National)"
            first_city = st_entry["cities"][0]["city"]
            return {
                "state": st_entry["state"],
                "city": city.strip() if city and city.strip() else first_city,
                "label": "India (National Benchmark)" if is_nat else f"{city.strip() if city and city.strip() else st_entry['state']}",
                "gold_diff_10g": st_entry["gold_diff_10g"],
                "silver_diff_kg": st_entry["silver_diff_kg"],
                "is_regional": not is_nat,
            }

    return {
        "state": "All India (National)",
        "city": "National Benchmark (IBJA)",
        "label": "India (National Benchmark)",
        "gold_diff_10g": 0,
        "silver_diff_kg": 0,
        "is_regional": False,
    }
