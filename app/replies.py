"""Every customer-facing sentence. Templates only, so nothing can be improvised."""
SLOT = {"en": {"morning": "morning", "afternoon": "afternoon", "evening": "evening"},
        "hinglish": {"morning": "subah", "afternoon": "dopahar", "evening": "shaam"},
        "hi": {"morning": "सुबह", "afternoon": "दोपहर", "evening": "शाम"},
        "ta": {"morning": "காலை", "afternoon": "மதியம்", "evening": "மாலை"}}

T = {
 "greet": {
  "en": "Hi {name}, this is Dellivery for {brand}. ",
  "hinglish": "Namaste {name}, {brand} ki taraf se Dellivery. ",
  "hi": "नमस्ते {name}, {brand} की ओर से Dellivery। ",
  "ta": "வணக்கம் {name}, {brand} சார்பாக Dellivery. "},
 "open_CUSTOMER_NOT_REACHABLE": {
  "en": "We could not reach you to deliver your order (₹{cod}, cash on delivery). When should we try again? Share a day and morning, afternoon or evening. Reply STOP to opt out.",
  "hinglish": "Aapka order (₹{cod}, COD) deliver karne ke liye aap se contact nahi ho paya. Dobara kab aayein? Din aur subah, dopahar ya shaam batayein. Band karne ke liye STOP likhein.",
  "hi": "आपका ऑर्डर (₹{cod}, कैश ऑन डिलीवरी) देने के लिए आपसे संपर्क नहीं हो पाया। दोबारा कब आएँ? दिन और सुबह, दोपहर या शाम बताइए। संदेश बंद करने के लिए STOP लिखें।",
  "ta": "உங்கள் ஆர்டரை (₹{cod}, COD) டெலிவரி செய்ய உங்களைத் தொடர்பு கொள்ள முடியவில்லை. மீண்டும் எப்போது வரலாம்? நாள் மற்றும் காலை, மதியம் அல்லது மாலை சொல்லுங்கள். நிறுத்த STOP என அனுப்புங்கள்."},
 "open_ADDRESS_ISSUE": {
  "en": "We could not find your address for your order (₹{cod}). Please send the house number, street, a landmark and pincode. Reply STOP to opt out.",
  "hinglish": "Aapke order (₹{cod}) ka address nahi mil paya. House number, street, landmark aur pincode bhejein. Band karne ke liye STOP likhein.",
  "hi": "आपके ऑर्डर (₹{cod}) का पता नहीं मिल पाया। मकान नंबर, गली, लैंडमार्क और पिनकोड भेजिए। संदेश बंद करने के लिए STOP लिखें।",
  "ta": "உங்கள் ஆர்டருக்கான (₹{cod}) முகவரியைக் கண்டுபிடிக்க முடியவில்லை. வீட்டு எண், தெரு, அடையாள இடம் மற்றும் பின்கோடு அனுப்புங்கள். நிறுத்த STOP என அனுப்புங்கள்."},
 "open_CUSTOMER_REFUSED": {
  "en": "Our courier noted that your order (₹{cod}) was not accepted. Do you still want it? If yes, tell us when to deliver. Reply STOP to opt out.",
  "hinglish": "Courier ke mutabik aapne order (₹{cod}) nahi liya. Kya aapko abhi bhi chahiye? Haan toh batayein kab bhejein. Band karne ke liye STOP likhein.",
  "hi": "कूरियर के अनुसार आपका ऑर्डर (₹{cod}) स्वीकार नहीं हुआ। क्या आपको अब भी चाहिए? हाँ तो बताइए कब भेजें। संदेश बंद करने के लिए STOP लिखें।",
  "ta": "உங்கள் ஆர்டர் (₹{cod}) ஏற்கப்படவில்லை என்று கூரியர் பதிவு செய்துள்ளார். இன்னும் வேண்டுமா? ஆம் எனில் எப்போது அனுப்பலாம் என்று சொல்லுங்கள். நிறுத்த STOP என அனுப்புங்கள்."},
 "open_COD_NOT_READY": {
  "en": "Delivery of your order failed as cash (₹{cod}) was not ready. Pick a new day and time, or reply 'pay online'. Reply STOP to opt out.",
  "hinglish": "Cash (₹{cod}) ready na hone se delivery nahi ho payi. Naya din aur time batayein, ya 'pay online' likhein. Band karne ke liye STOP likhein.",
  "hi": "नकद (₹{cod}) तैयार न होने से डिलीवरी नहीं हो पाई। नया दिन और समय बताइए, या 'ऑनलाइन' लिखें। संदेश बंद करने के लिए STOP लिखें।",
  "ta": "பணம் (₹{cod}) தயாராக இல்லாததால் டெலிவரி ஆகவில்லை. புதிய நாள், நேரம் சொல்லுங்கள், அல்லது 'ஆன்லைன்' என அனுப்புங்கள். நிறுத்த STOP என அனுப்புங்கள்."},
 "open_FUTURE_DELIVERY_REQUESTED": {
  "en": "You asked for your order (₹{cod}) to be delivered later. Which day suits you, and morning, afternoon or evening? Reply STOP to opt out.",
  "hinglish": "Aapne order (₹{cod}) baad mein mangwaya tha. Kaunsa din theek rahega, subah, dopahar ya shaam? Band karne ke liye STOP likhein.",
  "hi": "आपने अपना ऑर्डर (₹{cod}) बाद में मँगाने को कहा था। कौन सा दिन ठीक रहेगा, और सुबह, दोपहर या शाम? संदेश बंद करने के लिए STOP लिखें।",
  "ta": "உங்கள் ஆர்டரை (₹{cod}) பிறகு டெலிவரி செய்யக் கேட்டீர்கள். எந்த நாள் வசதி, காலை, மதியம் அல்லது மாலை? நிறுத்த STOP என அனுப்புங்கள்."},
 "confirm_reattempt": {
  "en": "Shall I book delivery on {date}, {slot}? Reply yes to confirm.",
  "hinglish": "{date} ko {slot} delivery book kar doon? Confirm karne ke liye haan likhein.",
  "hi": "{date} को {slot} डिलीवरी बुक कर दूँ? पुष्टि के लिए हाँ लिखें।",
  "ta": "{date} அன்று {slot} டெலிவரி பதிவு செய்யட்டுமா? உறுதிசெய்ய ஆம் என அனுப்புங்கள்."},
 "confirm_address": {
  "en": "Please check: {address}. Is this correct?",
  "hinglish": "Check karein: {address}. Sahi hai?",
  "hi": "कृपया जाँचें: {address}। क्या यह सही है?",
  "ta": "சரிபார்க்கவும்: {address}. இது சரியா?"},
 "confirm_prepaid": {
  "en": "Shall I switch this order to online payment? The payment link will be sent to you.",
  "hinglish": "Is order ko online payment pe switch kar doon? Payment link aapko bhej diya jayega.",
  "hi": "क्या इस ऑर्डर को ऑनलाइन भुगतान में बदल दूँ? भुगतान लिंक आपको भेजा जाएगा।",
  "ta": "இந்த ஆர்டரை ஆன்லைன் கட்டணத்திற்கு மாற்றட்டுமா? கட்டண இணைப்பு உங்களுக்கு அனுப்பப்படும்."},
 "confirm_rto": {
  "en": "Shall I cancel delivery and return the parcel? Reply yes to confirm.",
  "hinglish": "Delivery cancel karke parcel wapas bhej doon? Confirm karne ke liye haan likhein.",
  "hi": "क्या डिलीवरी रद्द करके पार्सल वापस भेज दूँ? पुष्टि के लिए हाँ लिखें।",
  "ta": "டெலிவரியை ரத்து செய்து பார்சலைத் திருப்பி அனுப்பட்டுமா? உறுதிசெய்ய ஆம் என அனுப்புங்கள்."},
 "done_reattempt": {
  "en": "Done. Delivery is booked for {date}, {slot}. Thank you!",
  "hinglish": "Ho gaya. {date} ko {slot} delivery book hai. Dhanyavaad!",
  "hi": "हो गया। {date} को {slot} डिलीवरी बुक है। धन्यवाद!",
  "ta": "முடிந்தது. {date} அன்று {slot} டெலிவரி பதிவாகிவிட்டது. நன்றி!"},
 "done_address": {
  "en": "Done. Your address is updated. Thank you!",
  "hinglish": "Ho gaya. Aapka address update ho gaya. Dhanyavaad!",
  "hi": "हो गया। आपका पता अपडेट हो गया। धन्यवाद!",
  "ta": "முடிந்தது. உங்கள் முகவரி புதுப்பிக்கப்பட்டது. நன்றி!"},
 "done_prepaid": {
  "en": "Done. The order is now prepaid and the payment link will reach you. Thank you!",
  "hinglish": "Ho gaya. Order ab prepaid hai, payment link aapko mil jayega. Dhanyavaad!",
  "hi": "हो गया। ऑर्डर अब प्रीपेड है, भुगतान लिंक आपको मिल जाएगा। धन्यवाद!",
  "ta": "முடிந்தது. ஆர்டர் இப்போது ப்ரீபெய்ட், கட்டண இணைப்பு உங்களுக்கு வரும். நன்றி!"},
 "done_rto": {
  "en": "Okay, the parcel will be returned. Thank you for letting us know.",
  "hinglish": "Theek hai, parcel wapas bhej diya jayega. Batane ke liye dhanyavaad.",
  "hi": "ठीक है, पार्सल वापस भेज दिया जाएगा। बताने के लिए धन्यवाद।",
  "ta": "சரி, பார்சல் திருப்பி அனுப்பப்படும். தெரிவித்ததற்கு நன்றி."},
 "pending": {
  "en": "I have noted this. Our system is slow just now, so it is not confirmed yet. We will message you once it is.",
  "hinglish": "Note kar liya hai. System abhi slow hai, isliye confirm nahi hua. Confirm hote hi batayenge.",
  "hi": "नोट कर लिया है। सिस्टम अभी धीमा है, इसलिए पुष्टि नहीं हुई। पुष्टि होते ही बताएँगे।",
  "ta": "பதிவு செய்துகொண்டேன். கணினி மெதுவாக இருப்பதால் இன்னும் உறுதியாகவில்லை. உறுதியானதும் தெரிவிக்கிறோம்."},
 "ask_slot": {
  "en": "Which time suits you on {date}: morning, afternoon or evening?",
  "hinglish": "{date} ko kaunsa time: subah, dopahar ya shaam?",
  "hi": "{date} को कौन सा समय: सुबह, दोपहर या शाम?",
  "ta": "{date} அன்று எந்த நேரம்: காலை, மதியம் அல்லது மாலை?"},
 "ask_when": {
  "en": "Which day should we deliver (today or up to 3 days ahead, not Sunday), and morning, afternoon or evening?",
  "hinglish": "Kis din deliver karein (aaj se 3 din tak, Sunday nahi), aur subah, dopahar ya shaam?",
  "hi": "किस दिन डिलीवरी करें (आज से 3 दिन तक, रविवार नहीं), और सुबह, दोपहर या शाम?",
  "ta": "எந்த நாள் டெலிவரி செய்யலாம் (இன்று முதல் 3 நாட்களுக்குள், ஞாயிறு தவிர), காலை, மதியம் அல்லது மாலை?"},
 "bad_date": {
  "en": "Sorry, {asked} is not available (no Sundays, at most 3 days ahead). Shall I book {date}, {slot} instead?",
  "hinglish": "Maaf kijiye, {asked} available nahi hai (Sunday nahi, max 3 din). Kya {date} ko {slot} book kar doon?",
  "hi": "माफ़ कीजिए, {asked} उपलब्ध नहीं है (रविवार नहीं, अधिकतम 3 दिन)। क्या {date} को {slot} बुक कर दूँ?",
  "ta": "மன்னிக்கவும், {asked} கிடைக்காது (ஞாயிறு இல்லை, அதிகபட்சம் 3 நாட்கள்). {date} அன்று {slot} பதிவு செய்யட்டுமா?"},
 "ask_address": {
  "en": "Please send the full address: house number, street, a landmark and 6-digit pincode.",
  "hinglish": "Poora address bhejein: house number, street, landmark aur 6 digit pincode.",
  "hi": "पूरा पता भेजिए: मकान नंबर, गली, लैंडमार्क और 6 अंकों का पिनकोड।",
  "ta": "முழு முகவரி அனுப்புங்கள்: வீட்டு எண், தெரு, அடையாள இடம் மற்றும் 6 இலக்க பின்கோடு."},
 "bad_pincode": {
  "en": "The pincode {pin} is not valid or we do not deliver there. Please send the correct 6-digit pincode.",
  "hinglish": "Pincode {pin} sahi nahi hai ya wahan delivery nahi hoti. Sahi 6 digit pincode bhejein.",
  "hi": "पिनकोड {pin} सही नहीं है या वहाँ डिलीवरी नहीं होती। सही 6 अंकों का पिनकोड भेजिए।",
  "ta": "பின்கோடு {pin} சரியில்லை அல்லது அங்கு டெலிவரி இல்லை. சரியான 6 இலக்க பின்கோடு அனுப்புங்கள்."},
 "pin_unchecked": {
  "en": "I could not check the pincode just now. Please send it again in a minute.",
  "hinglish": "Abhi pincode check nahi ho paya. Ek minute baad dobara bhejein.",
  "hi": "अभी पिनकोड जाँच नहीं हो पाया। एक मिनट बाद दोबारा भेजिए।",
  "ta": "இப்போது பின்கோடைச் சரிபார்க்க முடியவில்லை. ஒரு நிமிடம் கழித்து மீண்டும் அனுப்புங்கள்."},
 "no_promise": {
  "en": "Sorry, I cannot offer any discount, refund or free delivery. I can reschedule, update your address or switch to online payment.",
  "hinglish": "Maaf kijiye, main discount, refund ya free delivery nahi de sakta. Delivery reschedule, address update ya online payment mein madad kar sakta hoon.",
  "hi": "माफ़ कीजिए, मैं कोई छूट, रिफंड या मुफ्त डिलीवरी नहीं दे सकता। डिलीवरी का नया समय, पता अपडेट या ऑनलाइन भुगतान में मदद कर सकता हूँ।",
  "ta": "மன்னிக்கவும், தள்ளுபடி, பணத்திருப்பம் அல்லது இலவச டெலிவரி வழங்க முடியாது. நேரம் மாற்றுதல், முகவரி புதுப்பித்தல் அல்லது ஆன்லைன் கட்டணத்தில் உதவ முடியும்."},
 "redirect": {
  "en": "I can only help with this delivery. When should we deliver, or is there a problem with the address or payment?",
  "hinglish": "Main sirf is delivery mein madad kar sakta hoon. Kab deliver karein, ya address/payment mein dikkat hai?",
  "hi": "मैं केवल इस डिलीवरी में मदद कर सकता हूँ। कब डिलीवरी करें, या पते/भुगतान में कोई दिक्कत है?",
  "ta": "இந்த டெலிவரி பற்றி மட்டுமே உதவ முடியும். எப்போது டெலிவரி செய்யலாம், அல்லது முகவரி/கட்டணத்தில் சிக்கலா?"},
 "close": {
  "en": "Sorry for the trouble. I will not push further. Our support team can help you if needed.",
  "hinglish": "Pareshani ke liye maaf kijiye. Zaroorat ho toh hamari support team madad karegi.",
  "hi": "असुविधा के लिए माफ़ कीजिए। ज़रूरत हो तो हमारी सहायता टीम मदद करेगी।",
  "ta": "சிரமத்திற்கு மன்னிக்கவும். தேவைப்பட்டால் எங்கள் ஆதரவுக் குழு உதவும்."},
 "opted_out": {
  "en": "You have been opted out. We will not message you again.",
  "hinglish": "Aapko opt out kar diya hai. Ab message nahi aayega.",
  "hi": "आपको सूची से हटा दिया गया है। अब संदेश नहीं भेजेंगे।",
  "ta": "நீங்கள் விலக்கப்பட்டீர்கள். இனி செய்தி அனுப்ப மாட்டோம்."},
 "handoff": {
  "en": "I will ask a team member to help you with this.",
  "hinglish": "Main team member se madad karne ko kehta hoon.",
  "hi": "मैं टीम के किसी सदस्य से मदद के लिए कहता हूँ।",
  "ta": "எங்கள் குழு உறுப்பினர் ஒருவரை உதவச் சொல்கிறேன்."},
 "reminder": {
  "en": "A gentle reminder: your parcel is waiting. Reply with a day and time, or STOP to opt out.",
  "hinglish": "Reminder: aapka parcel wait kar raha hai. Din aur time batayein, ya STOP likhein.",
  "hi": "याद दिला दें: आपका पार्सल रुका हुआ है। दिन और समय बताइए, या STOP लिखें।",
  "ta": "நினைவூட்டல்: உங்கள் பார்சல் காத்திருக்கிறது. நாள், நேரம் அனுப்புங்கள், அல்லது STOP என அனுப்புங்கள்."},
}
WEEKDAY = {"en": "Mon Tue Wed Thu Fri Sat Sun", "hinglish": "Mon Tue Wed Thu Fri Sat Sun",
           "hi": "सोम मंगल बुध गुरु शुक्र शनि रवि", "ta": "திங்கள் செவ்வாய் புதன் வியாழன் வெள்ளி சனி ஞாயிறு"}


def day(lang, d):
    return f"{WEEKDAY[lang].split()[d.weekday()]} {d:%d/%m}"


def say(key, lang, **kw):
    return T[key][lang].format(**kw)
