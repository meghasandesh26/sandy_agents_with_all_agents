
from agents.user_entry import UserEntryAgent

agent = UserEntryAgent()

# Test all 22 scheduled Indian languages
test_queries = {
    "Assamese": "ধান খেতিত কিমান পানী লাগে?",
    "Bengali": "ধান চাষে কতটা জল লাগে?",
    "Bodo": "बिदा मा बिदै दं?",
    "Dogri": "धान दी फसल गी किन्ना पानी चाहिदा?",
    "Gujarati": "ડાંગરના પાકને કેટલું પાણી જોઈએ?",
    "Hindi": "धान की फसल को कितना पानी चाहिए?",
    "Kannada": "ಭತ್ತದ ಬೆಳೆಗೆ ಎಷ್ಟು ನೀರು ಬೇಕು?",
    "Kashmiri": "دھان فصل کٔژ پانی چھُ ضروری؟",
    "Konkani": "भाताच्या पिकाक कितले उदक जाय?",
    "Maithili": "धानक फसल लेल कतेक पानि चाही?",
    "Malayalam": "നെൽകൃഷിക്ക് എത്ര വെള്ളം ആവശ്യമാണ്?",
    "Manipuri": "চাউবা মখলদা করম্বা ঈশিং দরকার?",
    "Marathi": "भात पिकाला किती पाणी लागते?",
    "Nepali": "धान बालीलाई कति पानी चाहिन्छ?",
    "Odia": "ଧାନ ଫସଲ ପାଇଁ କେତେ ପାଣି ଆବଶ୍ୟକ?",
    "Punjabi": "ਝੋਨੇ ਦੀ ਫਸਲ ਨੂੰ ਕਿੰਨਾ ਪਾਣੀ ਚਾਹੀਦਾ ਹੈ?",
    "Sanskrit": "धान्यस्य क्षेत्राय कियत् जलम् आवश्यकम्?",
    "Santali": "ᱫᱟᱱ ᱥᱟᱹᱜᱟᱹᱨ ᱞᱟᱹᱜᱤᱫ ᱛᱤᱭᱚᱢ ᱫᱟᱜ ᱞᱟᱹᱠᱛᱤ?",
    "Sindhi": "فصل کي ڪيترو پاڻي گهرجي؟",
    "Tamil": "நெல் பயிருக்கு எவ்வளவு தண்ணீர் தேவை?",
    "Telugu": "వరి పంటకు ఎంత నీరు అవసరం?",
    "Urdu": "دھان کی فصل کو کتنا پانی چاہیے?"
}

print("=" * 60)
print("AGRIAGENT - ALL 22 LANGUAGE SELECTION TEST")
print("=" * 60)

passed = 0
failed = 0

for language, query in test_queries.items():

    result = agent.receive_text(query, language)

    if result["status"] == "success":
        print(f"PASS - {language} ({result['language']})")
        passed += 1
    else:
        print(f"FAIL - {language}: {result['message']}")
        failed += 1

print("=" * 60)
print("TOTAL LANGUAGES:", len(test_queries))
print("PASSED:", passed)
print("FAILED:", failed)
print("=" * 60)
