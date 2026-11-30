DEMO_SCHEMES = [
    {
        "id": "pm-kisan", "name": "PM-KISAN", "name_te": "పీఎం-కిసాన్",
        "category": "Agriculture", "states": ["All India"], "verified": False,
        "tag": "Sample record",
        "summary": "A Central Sector Scheme that provides income support to eligible landholding farmer families, subject to official scheme exclusions.",
        "summary_te": "అర్హులైన భూమి పట్టాదార రైతు కుటుంబాలకు అధికారిక పథకం నిబంధనల ప్రకారం ఆదాయ సహాయం అందించే కేంద్ర పథకం.",
        "benefits": ["₹6,000 per year in eligible installments, subject to official rules", "Direct benefit transfer to an eligible bank account"],
        "benefits_te": ["అధికారిక నియమాలకు లోబడి అర్హత కలిగిన వాయిదాలలో సంవత్సరానికి ₹6,000", "అర్హతగల బ్యాంకు ఖాతాకు ప్రత్యక్ష నగదు బదిలీ"],
        "eligibility": [
            {"id": "landholding", "label": "Eligible landholding must be verified against official land records", "label_te": "అర్హమైన భూమి పట్టాదారుని అధికారిక భూ రికార్డులతో ధృవీకరించాలి", "type": "unknown", "field": "landholding"},
            {"id": "exclusions", "label": "Scheme exclusions must be checked through the official process", "label_te": "పథక మినహాయింపులను అధికారిక ప్రక్రియలో తనిఖీ చేయాలి", "type": "unknown", "field": "exclusions"}
        ],
        "documents": [
            {"id": "aadhaar", "name": "Aadhaar / identity document", "name_te": "ఆధార్ / గుర్తింపు పత్రం", "purpose": "Identity verification", "purpose_te": "గుర్తింపు ధృవీకరణ", "how": "Use an existing official identity document and verify details on the official portal.", "how_te": "అధికారిక గుర్తింపు పత్రాన్ని ఉపయోగించి అధికారిక పోర్టల్లో వివరాలు ధృవీకరించండి.", "link": "https://pmkisan.gov.in/"},
            {"id": "land", "name": "Land ownership records", "name_te": "భూమి యాజమాన్య రికార్డులు", "purpose": "Verify eligibility as a landholding farmer", "purpose_te": "భూమి పట్టాదారు రైతు అర్హతను ధృవీకరించు", "how": "Obtain records from the relevant state land-record or revenue office.", "how_te": "సంబంధిత రాష్ట్ర భూమి రికార్డులు లేదా రెవెన్యూ కార్యాలయం నుండి పొందండి.", "link": "https://pmkisan.gov.in/"},
            {"id": "bank", "name": "Bank account and IFSC", "name_te": "బ్యాంకు ఖాతా మరియు IFSC", "purpose": "Receive benefit by bank transfer", "purpose_te": "బ్యాంకు బదిలీ ద్వారా ప్రయోజనం పొందేలా", "how": "Use a bank passbook or account statement issued to the applicant.", "how_te": "దరఖాస్తుదారుడికి జారీ చేసిన బ్యాంకు పాస్‌బుక్ లేదా స్టేట్మెంట్ ఉపయోగించండి.", "link": "https://pmkisan.gov.in/"}
        ],
        "procedure": ["Check eligibility and exclusions on the official portal", "Complete farmer registration through an authorised channel", "Verify Aadhaar, land record and bank details", "Track status on the official portal"],
        "procedure_te": ["అధికారిక పోర్టల్లో అర్హత మరియు మినహాయింపులు చూడండి", "అధికారిక చానల్ ద్వారా రైతు నమోదు పూర్తి చేయండి", "ఆధార్, భూమి రికార్డు మరియు బ్యాంకు వివరాలు ధృవీకరించండి", "అధికారిక పోర్టల్లో స్థితి చూడండి"],
        "source_label": "PM-KISAN official portal", "official_source": "https://pmkisan.gov.in/",
        "application_link": "https://pmkisan.gov.in/",
        "assistant_hint": "Please verify landholding, exclusions and required records on the PM-KISAN official portal before deciding eligibility."
    },
    {
        "id": "pmjay", "name": "Ayushman Bharat – PM-JAY", "name_te": "ఆయుష్మాన్ భారత్ – పీఎం-జే",
        "category": "Healthcare", "states": ["All India"], "verified": False,
        "tag": "Sample record",
        "summary": "A health assurance scheme providing coverage of up to ₹5 lakh per eligible family per year at empanelled hospitals.",
        "summary_te": "అర్హులైన కుటుంబానికి ఎంపేనల్ ఆసుపత్రుల్లో సంవత్సరానికి ₹5 లక్షల వరకు ఆరోగ్య కవరేజీ ఇచ్చే పథకం.",
        "benefits": ["Health cover up to ₹5 lakh per eligible family each year", "Cashless or paperless access at empanelled public/private hospitals"],
        "benefits_te": ["అర్హులైన కుటుంబానికి సంవత్సరానికి ₹5 లక్షల వరకు ఆరోగ్య కవరేజీ", "ఎంపేనల్ ప్రభుత్వ/ప్రైవేట్ ఆసుపత్రుల్లో నగదు లేకుండా లేదా కాగితం లేకుండా సేవ"],
        "eligibility": [
            {"id": "beneficiary", "label": "Check whether the family appears in the official beneficiary database", "label_te": "కుటుంబం అధికారిక లబ్ధిదారుల డేటాబేసులో ఉందో లేదో తనిఖీ చేయండి", "type": "unknown", "field": "beneficiary"},
            {"id": "verification", "label": "Beneficiary identity and e-KYC must be confirmed through an authorised channel", "label_te": "అధీకృత మార్గంలో లబ్ధిదారు గుర్తింపు మరియు ఈ-కేవైసీ ధృవీకరించాలి", "type": "unknown", "field": "verification"}
        ],
        "documents": [
            {"id": "aadhaar", "name": "Aadhaar or approved identity proof", "name_te": "ఆధార్ లేదా ఆమోదించబడిన గుర్తింపు పత్రం", "purpose": "Verify family and beneficiary identity", "purpose_te": "కుటుంబం మరియు లబ్ధిదారుల గుర్తింపును ధృవీకరించు", "how": "Use identity documents accepted by the beneficiary portal or an Ayushman Mitra.", "how_te": "లబ్ధిదారు పోర్టల్ లేదా ఆయుష్మాన్ మిత్ర ఆమోదించిన గుర్తింపు పత్రాన్ని ఉపయోగించండి.", "link": "https://nha.gov.in/PM-JAY"},
            {"id": "ration", "name": "Ration / family identity record", "name_te": "రేషన్ / కుటుంబ గుర్తింపు రికార్డు", "purpose": "Help verify inclusion in the beneficiary database", "purpose_te": "లబ్ధిదారు డేటాబేసులో చేరినట్లు ధృవీకరించడంలో సహాయపడుతుంది", "how": "Check with the official beneficiary portal or an authorised support centre.", "how_te": "అధికారిక లబ్ధిదారు పోర్టల్ లేదా అధీకృత సహాయ కేంద్రంలో చూడండి.", "link": "https://nha.gov.in/PM-JAY"}
        ],
        "procedure": ["Check beneficiary eligibility on the official portal", "Complete e-KYC through an authorised channel", "Obtain or locate an eligible Ayushman card", "Visit an empanelled hospital"],
        "procedure_te": ["అధికారిక పోర్టల్లో లబ్ధిదారు అర్హత చూడండి", "అధీకృత చానల్ ద్వారా ఇ-కేవైసీ పూర్తి చేయండి", "అర్హతగల ఆయుష్మాన్ కార్డు పొందండి లేదా కనిపెట్టండి", "ఎంపేనల్ ఆసుపత్రికి వెళ్లండి"],
        "source_label": "National Health Authority – PM-JAY", "official_source": "https://nha.gov.in/PM-JAY",
        "application_link": "https://beneficiary.nha.gov.in/",
        "assistant_hint": "Eligibility is determined through the official beneficiary database and e-KYC process; use the National Health Authority portal for verification."
    },
    {
        "id": "pmay-u", "name": "PM Awas Yojana – Urban", "name_te": "పీఎం ఆవాస్ యోజన – పట్టణం",
        "category": "Housing", "states": ["All India"], "verified": False,
        "tag": "Sample record",
        "summary": "An urban housing assistance programme for eligible beneficiaries, administered under official mission components and state/UT implementation rules.",
        "summary_te": "అధికారిక మిషన్ విభాగాలు మరియు రాష్ట్ర/కేంద్రపాలిత ప్రాంత నిబంధనల ప్రకారం అర్హులైన పట్టణ లబ్ధిదారులకు గృహ సహాయం.",
        "benefits": ["Housing assistance under an applicable mission component", "Benefits vary by location and official implementation category"],
        "benefits_te": ["వర్తించే మిషన్ విభాగం కింద గృహ సహాయం", "ప్రదేశం మరియు అధికారిక అమలు వర్గం ప్రకారం ప్రయోజనం మారుతుంది"],
        "eligibility": [
            {"id": "income", "label": "Household income group must be verified for the applicable mission component", "label_te": "వర్తించే మిషన్ విభాగానికి కుటుంబ ఆదాయ వర్గాన్ని ధృవీకరించాలి", "type": "unknown", "field": "annual_income"},
            {"id": "residence", "label": "Applicant should seek urban housing assistance", "label_te": "దరఖాస్తుదారు పట్టణ గృహ సహాయం కోరాలి", "type": "text", "field": "residence", "value": "Urban"},
            {"id": "house", "label": "Applicant should not possess a pucca house under applicable rules", "label_te": "వర్తించే నియమాల ప్రకారం దరఖాస్తుదారుకు పక్కా ఇల్లు ఉండకూడదు", "type": "unknown", "field": "house_status"}
        ],
        "documents": [
            {"id": "aadhaar", "name": "Aadhaar / identity proof", "name_te": "ఆధార్ / గుర్తింపు పత్రం", "purpose": "Beneficiary identity verification", "purpose_te": "లబ్ధిదారు గుర్తింపు ధృవీకరణ", "how": "Keep an existing valid identity document for official verification.", "how_te": "అధికారిక ధృవీకరణ కోసం చెల్లుబాటు అయ్యే గుర్తింపు పత్రాన్ని ఉంచుకోండి.", "link": "https://pmay-urban.gov.in/"},
            {"id": "income", "name": "Income or self-declaration record", "name_te": "ఆదాయ లేదా స్వీయ-ప్రకటన రికార్డు", "purpose": "Verify income category", "purpose_te": "ఆదాయ వర్గాన్ని ధృవీకరించు", "how": "Use documents or declarations accepted by the relevant implementing authority.", "how_te": "సంబంధిత అమలు సంస్థ ఆమోదించిన పత్రాలు లేదా ప్రకటనలను ఉపయోగించండి.", "link": "https://pmay-urban.gov.in/"},
            {"id": "property", "name": "Property / residence record", "name_te": "ఆస్తి / నివాస రికార్డు", "purpose": "Verify current housing status", "purpose_te": "ప్రస్తుత గృహ స్థితిని ధృవీకరించు", "how": "Obtain applicable local land or residence records from the authorised office.", "how_te": "వర్తించే స్థానిక భూమి లేదా నివాస రికార్డులను అధీకృత కార్యాలయం నుండి పొందండి.", "link": "https://pmay-urban.gov.in/"}
        ],
        "procedure": ["Check the applicable PMAY-U component and local rules", "Apply through an authorised implementing body", "Submit and verify required beneficiary details", "Track application on the official portal"],
        "procedure_te": ["వర్తించే పీఎం-ఏవై-యూ విభాగం మరియు స్థానిక నియమాలు చూడండి", "అధీకృత అమలు సంస్థ ద్వారా దరఖాస్తు చేయండి", "అవసరమైన లబ్ధిదారు వివరాలు సమర్పించి ధృవీకరించండి", "అధికారిక పోర్టల్లో దరఖాస్తును ట్రాక్ చేయండి"],
        "source_label": "PMAY-U official portal", "official_source": "https://pmay-urban.gov.in/",
        "application_link": "https://pmaymis.gov.in/",
        "assistant_hint": "Benefit, income category and housing eligibility depend on the applicable PMAY-U component and local implementation rules."
    }
]
