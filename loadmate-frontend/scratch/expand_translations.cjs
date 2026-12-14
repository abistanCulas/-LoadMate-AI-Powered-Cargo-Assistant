const fs = require('fs');
const path = require('path');

const filePath = path.join(__dirname, '../src/services/translations.js');
let content = fs.readFileSync(filePath, 'utf8');

const additionalTranslations = {
  // Statuses
  statusInTransit: {
    en: "In Transit",
    ta: "பயணத்தில்",
    si: "ප්‍රවාහනයේ",
  },
  statusMatched: {
    en: "Matched",
    ta: "பொருத்தப்பட்டது",
    si: "සම්බන්ධයි",
  },
  statusAccepted: {
    en: "Accepted",
    ta: "ஏற்றுக்கொள்ளப்பட்டது",
    si: "භාරගන්නා ලදී",
  },
  statusCompleted: {
    en: "Completed",
    ta: "நிறைவடைந்தது",
    si: "සම්පූර්ණයි",
  },
  statusPending: {
    en: "Pending",
    ta: "நிலுவையில்",
    si: "පොරොත්තුවේ",
  },
  statusAvailable: {
    en: "Available",
    ta: "கிடைக்கக்கூடியது",
    si: "ලබාගත හැකිය",
  },
  statusApproved: {
    en: "Approved",
    ta: "அங்கீகரிக்கப்பட்டது",
    si: "අනුමතයි",
  },
  statusSuspended: {
    en: "Suspended",
    ta: "இடைநிறுத்தப்பட்டது",
    si: "අත්හිටුවන ලදී",
  },
  statusActive: {
    en: "Active",
    ta: "செயலில்",
    si: "ක්‍රියාකාරී",
  },
  statusInactive: {
    en: "Inactive",
    ta: "செயலற்றது",
    si: "අක්‍රියයි",
  },
  statusCancelled: {
    en: "Cancelled",
    ta: "ரத்து செய்யப்பட்டது",
    si: "අවලංගුයි",
  },

  // Cargo produce types
  cargoCabbage: {
    en: "Cabbage",
    ta: "முட்டைக்கோஸ்",
    si: "ගෝවා",
  },
  cargoCarrot: {
    en: "Carrot",
    ta: "கேரட்",
    si: "කැරට්",
  },
  cargoPotato: {
    en: "Potato",
    ta: "உருளைக்கிழங்கு",
    si: "අල",
  },
  cargoTomato: {
    en: "Tomato",
    ta: "தக்காளி",
    si: "තක්කාලි",
  },
  cargoLeeks: {
    en: "Leeks",
    ta: "லீக்ஸ்",
    si: "ලීක්ස්",
  },
  cargoBeans: {
    en: "Beans",
    ta: "பீன்ஸ்",
    si: "බෝංචි",
  },
  cargoOtherProduce: {
    en: "Other Produce",
    ta: "பிற விவசாய பொருட்கள்",
    si: "වෙනත් කෘෂි නිෂ්පාදන",
  },

  // Units
  unitBags: {
    en: "Bags",
    ta: "மூட்டைகள்",
    si: "මලු",
  },
  unitBoxes: {
    en: "Boxes",
    ta: "பெட்டிகள்",
    si: "පෙට්ටි",
  },
  unitCrates: {
    en: "Crates",
    ta: "கூடைகள்",
    si: "ක්‍රේට්ස්",
  },
  unitSacks: {
    en: "Sacks",
    ta: "சாக்குகள்",
    si: "ගෝනි",
  },
  unitBundles: {
    en: "Bundles",
    ta: "கட்டுகள்",
    si: "මිටි",
  },

  // Common UI labels
  orderId: {
    en: "Order ID",
    ta: "கோரிக்கை எண்",
    si: "ඇණවුම් අංකය",
  },
  orderCode: {
    en: "Order Code",
    ta: "கோரிக்கை குறியீடு",
    si: "ඇණවුම් කේතය",
  },
  netFare: {
    en: "Net Fare",
    ta: "நிகர கட்டணம்",
    si: "ශුද්ධ ගාස්තුව",
  },
  payload: {
    en: "Payload",
    ta: "சுமை எடை",
    si: "භාණ්ඩ බර",
  },
  optionalLabel: {
    en: "Optional",
    ta: "விருப்பமானது",
    si: "විකල්පයි",
  },
  portal: {
    en: "Portal",
    ta: "தளம்",
    si: "ද්වාරය",
  },
  searchPlaceholder: {
    en: "Search...",
    ta: "தேடுக...",
    si: "සොයන්න...",
  },
  close: {
    en: "Close",
    ta: "மூடுக",
    si: "වසන්න",
  },
  dismiss: {
    en: "Dismiss",
    ta: "விலக்குக",
    si: "ඉවත් කරන්න",
  },
  total: {
    en: "Total",
    ta: "மொத்தம்",
    si: "මුළු",
  },
  today: {
    en: "Today",
    ta: "இன்று",
    si: "අද",
  },
  tomorrow: {
    en: "Tomorrow",
    ta: "நாளை",
    si: "හෙට",
  },

  // Notifications
  notifications: {
    en: "Notifications",
    ta: "அறிவிப்புகள்",
    si: "දැනුම්දීම්",
  },
  notificationsNew: {
    en: "New",
    ta: "புதியது",
    si: "නව",
  },
  notifCargoMatchedTitle: {
    en: "Cargo Matched!",
    ta: "சுமை பொருத்தப்பட்டது!",
    si: "භාණ්ඩ සම්බන්ධ විය!",
  },
  notifCargoMatchedDesc: {
    en: "Driver Nimal Silva accepted #LM1024.",
    ta: "சாரதி நிமால் சில்வா #LM1024 ஐ ஏற்றார்.",
    si: "රියදුරු නිමාල් සිල්වා #LM1024 භාරගත්තේය.",
  },
  notifDetourTitle: {
    en: "New Detour Opportunity",
    ta: "புதிய மாற்று வழி வாய்ப்பு",
    si: "නව අතිරේක ප්‍රවාහන අවස්ථාවක්",
  },
  notifDetourDesc: {
    en: "Cabbage load available in Welimada.",
    ta: "வெலிமடவில் முட்டைக்கோஸ் சுமை உள்ளது.",
    si: "වැලිමඩ ගෝවා තොගයක් ප්‍රවාහනයට තිබේ.",
  },

  // Landing Page specifics
  landingBadge: {
    en: "Sri Lanka's 1st Agricultural Cargo Detour Platform",
    ta: "இலங்கையின் முதலாவது விவசாய சுமை மாற்று வழி தளம்",
    si: "ශ්‍රී ලංකාවේ ප්‍රථම කෘෂිකාර්මික ප්‍රවාහන සේවා වේදිකාව",
  },
  landingCheck1: {
    en: "Find nearby return-trip transport",
    ta: "அருகிலுள்ள மீள்-பயண வாகனங்களைக் கண்டறியுங்கள்",
    si: "ආසන්නයේ ඇති ආපසු එන වාහන සොයාගන්න",
  },
  landingCheck2: {
    en: "Save up to 40% on freight costs",
    ta: "போக்குவரத்து கட்டணத்தில் 40% வரை சேமியுங்கள்",
    si: "ප්‍රවාහන වියදමෙන් 40% දක්වා ඉතිරි කරගන්න",
  },
  landingCheck3: {
    en: "AI & Voice booking (Tamil | Sinhala | English)",
    ta: "AI மற்றும் குரல் வழி பதிவு (தமிழ் | சிங்களம் | ஆங்கிலம்)",
    si: "AI සහ හඬ මඟින් වෙන්කරවා ගැනීම (දෙමළ | සිංහල | ඉංග්‍රීසි)",
  },
  landingCheck4: {
    en: "Real-time GPS road tracking & pricing",
    ta: "நேரடி GPS கண்காணிப்பு மற்றும் வெளிப்படையான விலை",
    si: "සජීවී GPS මාර්ග නිරීක්ෂණය සහ නිවැරදි මිල ගණන්",
  },
  corridorBadge: {
    en: "Welimada to Colombo Corridor",
    ta: "வெலிமடை முதல் கொழும்பு வரையான பாதை",
    si: "වැලිමඩ සිට කොළඹ දක්වා ප්‍රවාහන මාර්ගය",
  },
  corridorDesc: {
    en: "Connecting Upcountry Farmers directly with Wholesale Markets",
    ta: "மலையக விவசாயிகளை நேரடியாக மொத்த விற்பனை சந்தைகளுடன் இணைக்கிறது",
    si: "උඩරට ගොවීන් සෘජුවම තොග වෙළෙඳපොළවල් හා සම්බන්ධ කිරීම",
  },
  returnEfficiencyTitle: {
    en: "Return-Trip Efficiency",
    ta: "மீள்-பயண செயல்திறன்",
    si: "ආපසු ගමන් කාර්යක්ෂමතාව",
  },
  returnEfficiencyDesc: {
    en: "100% Zero-Empty Runs",
    ta: "100% வெற்று ஓட்டங்கள் தவிர்ப்பு",
    si: "100% හිස් ගමන් වැළැක්වීම",
  },
  whySubtitle: {
    en: "A comprehensive logistical ecosystem purpose-built for Sri Lankan farmers, lorry drivers, and agricultural traders.",
    ta: "இலங்கை விவசாயிகள், லொறி சாரதிகள் மற்றும் வர்த்தகர்களுக்காக பிரத்யேகமாக உருவாக்கப்பட்ட தளவாட அமைப்பு.",
    si: "ශ්‍රී ලාංකික ගොවීන්, ලොරි රියදුරන් සහ වෙළඳුන් වෙනුවෙන්ම නිර්මාණය කළ ප්‍රවාහන පද්ධතියක්.",
  },
  howItWorksSubtitle: {
    en: "Simple 3-step return-trip logistics for Sri Lanka's agricultural supply chain.",
    ta: "இலங்கை விவசாய விநியோகச் சங்கிலிக்கான எளிய 3-படி மீள்-பயண தளவாடங்கள்.",
    si: "ශ්‍රී ලංකාවේ කෘෂි සැපයුම් දාමය සඳහා සරල පියවර 3 ක ප්‍රවාහන ක්‍රමවේදය.",
  },
  step1Title: {
    en: "Create Cargo Request",
    ta: "சுமை கோரிக்கையை உருவாக்குங்கள்",
    si: "භාණ්ඩ ප්‍රවාහන ඉල්ලීම සාදන්න",
  },
  step1Desc: {
    en: "Farmers enter or speak cargo details via AI voice in Tamil, Sinhala, or English.",
    ta: "விவசாயிகள் தமிழ், சிங்களம் அல்லது ஆங்கிலத்தில் AI குரல் வழியாக விவரங்களை உள்ளிடலாம்.",
    si: "ගොවීන්ට දෙමළ, සිංහල හෝ ඉංග්‍රීසි හඬ මඟින් විස්තර පහසුවෙන් ලබාදිය හැක.",
  },
  step2Title: {
    en: "Smart Match with Driver",
    ta: "சாரதியுடன் அறிவார்ந்த பொருத்தம்",
    si: "රියදුරෙකු සමඟ ස්මාර්ට් සම්බන්ධ වීම",
  },
  step2Desc: {
    en: "Nearby return-trip drivers receive cargo notifications on Web & Telegram to accept.",
    ta: "அருகிலுள்ள மீள்-பயண சாரதிகள் இணையதளம் மற்றும் டெலிகிராமில் சுமை அறிவிப்புகளைப் பெற்று ஏற்கலாம்.",
    si: "ආසන්නයේ සිටින ආපසු එන රියදුරන්ට වෙබ් සහ ටෙලිග්‍රෑම් හරහා දැනුම්දීම් ලැබේ.",
  },
  step3Title: {
    en: "Track & Complete",
    ta: "கண்காணித்து நிறைவு செய்யுங்கள்",
    si: "නිරීක්ෂණය කර සම්පූර්ණ කරන්න",
  },
  step3Desc: {
    en: "Follow delivery with live GPS road polyline until safe delivery at wholesale market.",
    ta: "மொத்த சந்தைக்கு சென்றடையும் வரை நேரடி GPS பாதை மூலம் விநியோகத்தை கண்காணிக்கவும்.",
    si: "තොග වෙළෙඳපොළට සුරක්ෂිතව ළඟා වන තෙක් සජීවී GPS මාර්ගය ඔස්සේ නිරීක්ෂණය කරන්න.",
  },
  footerInnovation: {
    en: "Sri Lanka Agricultural Logistics Innovation",
    ta: "இலங்கை விவசாய தளவாட புத்தாக்கம்",
    si: "ශ්‍රී ලංකා කෘෂිකාර්මික ප්‍රවාහන නවෝත්පාදනය",
  },

  // Auth / Role Selection specifics
  selectPortalRole: {
    en: "Select Portal Role",
    ta: "தள பங்கை தேர்ந்தெடுக்கவும்",
    si: "ප්‍රවේශ භූමිකාව තෝරන්න",
  },
  verifiedPlatform: {
    en: "Verified Platform",
    ta: "சரிபார்க்கப்பட்ட தளம்",
    si: "තහවුරු කළ වේදිකාව",
  },
  nationwideNetwork: {
    en: "Nationwide Network",
    ta: "நாடு தழுவிய நெட்வொர்க்",
    si: "දිවයින පුරා ජාලය",
  },
  joinCommunityTitle: {
    en: "Join the LoadMate Community as a Farmer or Driver",
    ta: "விவசாயியாக அல்லது சாரதியாக LoadMate சமூகத்தில் இணையுங்கள்",
    si: "ගොවියෙකු හෝ රියදුරෙකු ලෙස LoadMate ප්‍රජාවට එක්වන්න",
  },
  joinPoint1: {
    en: "Post or find cargo return-trips effortlessly",
    ta: "சுமை மீள்-பயணங்களை எளிதாக பதிவிடுங்கள் அல்லது கண்டறியுங்கள்",
    si: "ආපසු එන ගමන් සඳහා භාණ්ඩ පහසුවෙන් සොයාගන්න",
  },
  joinPoint2: {
    en: "Get fair pricing calculated via road distance & payload",
    ta: "தூரம் மற்றும் சுமை எடை அடிப்படையில் நியாயமான கட்டணத்தைப் பெறுங்கள்",
    si: "මාර්ග දුර සහ බර අනුව සාධාරණ මිලක් ලබාගන්න",
  },
  joinPoint3: {
    en: "Track cargo live on interactive Sri Lankan road maps",
    ta: "இலங்கை வரைபடங்களில் சுமையை நேரலையாகக் கண்காணியுங்கள்",
    si: "සජීවී ශ්‍රී ලංකා මාර්ග සිතියම් ඔස්සේ නිරීක්ෂණය කරන්න",
  },
  joinPoint4: {
    en: "Empower local vegetable growers and logistics operators",
    ta: "உள்ளூர் காய்கறி விவசாயிகள் மற்றும் போக்குவரத்து சாரதிகளை மேம்படுத்துங்கள்",
    si: "දේශීය එළවළු ගොවීන් සහ රියදුරන් සවිබල ගන්වන්න",
  },
  chooseRoleTitle: {
    en: "Choose Your Role",
    ta: "உங்கள் பங்கைத் தேர்ந்தெடுக்கவும்",
    si: "ඔබගේ භූමිකාව තෝරන්න",
  },
  chooseRoleSubtitle: {
    en: "Select how you would like to use LoadMate to optimize agricultural transport across Sri Lanka.",
    ta: "இலங்கை முழுவதும் விவசாய போக்குவரத்தை மேம்படுத்த LoadMate ஐ எவ்வாறு பயன்படுத்த விரும்புகிறீர்கள் என்பதைத் தேர்ந்தெடுக்கவும்.",
    si: "ශ්‍රී ලංකාව පුරා කෘෂි ප්‍රවාහනය පහසු කරගැනීමට ඔබ LoadMate භාවිතා කිරීමට කැමති ආකාරය තෝරන්න.",
  },
  farmerCardDesc: {
    en: "Book transport for your fresh vegetable and crop harvest, get fair pricing, and track your delivery in real-time.",
    ta: "உங்கள் புதிய காய்கறி அறுவடைக்கு வாகனத்தை பதிவு செய்யுங்கள், நியாயமான விலையைப் பெறுங்கள் மற்றும் நேரலையாகக் கண்காணியுங்கள்.",
    si: "ඔබගේ එළවළු සහ අස්වැන්න සඳහා ප්‍රවාහනය වෙන්කරවා ගන්න, සාධාරණ මිලක් සහ සජීවී නිරීක්ෂණය ලබාගන්න.",
  },
  driverCardDesc: {
    en: "Find cargo return-trip requests, utilize empty spare vehicle capacity along your corridor, and earn extra income.",
    ta: "சுமை மீள்-பயணக் கோரிக்கைகளைக் கண்டறியுங்கள், உங்கள் வாகனத்தின் காலி இடத்தை பயன்படுத்தி கூடுதல் வருமானம் ஈட்டுங்கள்.",
    si: "ආපසු ගමන් භාණ්ඩ ඉල්ලීම් ලබාගන්න, වාහනයේ හිස් ඉඩ ප්‍රයෝජනයට ගෙන අමතර ආදායමක් උපයන්න.",
  },
  resetPasswordAlert: {
    en: "Password reset instructions sent to your registered phone number.",
    ta: "கடவுச்சொல் மீட்டமைப்பு வழிமுறைகள் உங்கள் பதிவு செய்யப்பட்ட தொலைபேசி எண்ணிற்கு அனுப்பப்பட்டுள்ளன.",
    si: "මුරපදය යළි සැකසීමේ උපදෙස් ඔබගේ ලියාපදිංචි දුරකථන අංකයට යවන ලදී.",
  },

  // Farmer Flow
  activeShipmentsSubtitle: {
    en: "Active shipments and recent return trips",
    ta: "செயலில் உள்ள ஏற்றுமதிகள் மற்றும் சமீபத்திய மீள்-பயணங்கள்",
    si: "ක්‍රියාකාරී ප්‍රවාහන සහ මෑතකාලීන ආපසු ගමන්",
  },
  thisSeason: {
    en: "This Season",
    ta: "இந்த பருவம்",
    si: "මෙම කන්නය",
  },
  valleyProduce: {
    en: "Welimada Valley Fresh Produce",
    ta: "வெலிமடை பள்ளத்தாக்கு புதிய விளைபொருட்கள்",
    si: "වැලිමඩ නිම්නයේ නැවුම් එළවළු",
  },
  produceTransported: {
    en: "Produce Transported",
    ta: "கொண்டு செல்லப்பட்ட விளைபொருட்கள்",
    si: "ප්‍රවාහනය කළ නිෂ්පාදන",
  },
  logisticsSavings: {
    en: "Logistics Savings",
    ta: "தளவாட சேமிப்பு",
    si: "ප්‍රවාහන ඉතිරිය",
  },
  foodWasteReduced: {
    en: "Food Waste Reduced",
    ta: "குறைக்கப்பட்ட உணவு விரயம்",
    si: "අඩු කළ ආහාර නාස්තිය",
  },
  orderDispatchedSuccess: {
    en: "Order Dispatched Successfully",
    ta: "சுமை கோரிக்கை வெற்றிகரமாக அனுப்பப்பட்டது",
    si: "ඇණවුම සාර්ථකව යවන ලදී",
  },
  orderDispatchedMsg: {
    en: "Your cargo order has been submitted and broadcasted to return-trip lorries along the corridor.",
    ta: "உங்கள் சுமை கோரிக்கை சமர்ப்பிக்கப்பட்டு இந்த பாதையிலுள்ள மீள்-பயண லொறிகளுக்கு அனுப்பப்பட்டுள்ளது.",
    si: "ඔබගේ භාණ්ඩ ඇණවුම ඉදිරිපත් කර මාර්ගයේ ආපසු එන ලොරි රථ වෙත යොමු කරන ලදී.",
  },
  createAnotherRequest: {
    en: "Create Another Request",
    ta: "மற்றொரு கோரிக்கையை உருவாக்குங்கள்",
    si: "තවත් ඉල්ලීමක් සාදන්න",
  },
  corridorRoute: {
    en: "Corridor Route",
    ta: "பயணப் பாதை",
    si: "ප්‍රවාහන මාර්ගය",
  },
  transcribedVoice: {
    en: "Transcribed Voice:",
    ta: "படியெடுக்கப்பட்ட குரல்:",
    si: "පිටපත් කළ හඬ:",
  },
  voiceExample: {
    en: 'Example: "I have 4 bags of cabbage from Welimada to Peliyagoda today evening."',
    ta: 'உதாரணம்: "இன்று மாலை வெலிமடவிலிருந்து பேலியகொடவுக்கு 4 மூட்டை முட்டைக்கோஸ் கொண்டு செல்ல வேண்டும்."',
    si: 'උදාහරණ: "මට අද සවස වැලිමඩ සිට පෑලියගොඩට ගෝවා මලු 4ක් ප්‍රවාහනය කිරීමට ඇත."',
  },
  orderPlacedMilestone: {
    en: "Order Confirmed",
    ta: "கோரிக்கை உறுதிப்படுத்தப்பட்டது",
    si: "ඇණවුම තහවුරුයි",
  },
  driverAssignedMilestone: {
    en: "Driver Assigned",
    ta: "சாரதி நியமிக்கப்பட்டார்",
    si: "රියදුරු පත් කරන ලදී",
  },
  pickedUpMilestone: {
    en: "Picked Up",
    ta: "ஏற்றப்பட்டது",
    si: "භාණ්ඩ පටවන ලදී",
  },
  noOrdersFound: {
    en: "No cargo orders found for the selected filter.",
    ta: "தேர்ந்தெடுக்கப்பட்ட வடிகட்டலுக்கு ஏற்ப சுமை கோரிக்கைகள் இல்லை.",
    si: "තෝරාගත් පෙරහනට අදාළ ඇණවුම් කිසිවක් හමු නොවීය.",
  },
  orderDetails: {
    en: "Order Details",
    ta: "கோரிக்கை விவரங்கள்",
    si: "ඇණවුම් විස්තර",
  },
  freshProduce: {
    en: "Fresh Produce",
    ta: "புதிய விளைபொருட்கள்",
    si: "නැවුම් නිෂ්පාදන",
  },
  trackOnMap: {
    en: "Track on Map",
    ta: "வரைபடத்தில் காண்க",
    si: "සිතියමේ නිරීක්ෂණය කරන්න",
  },
  tripsCompleted: {
    en: "trips completed",
    ta: "பயணங்கள் நிறைவு",
    si: "ගමන් සම්පූර්ණයි",
  },
  gpsActive: {
    en: "GPS Active",
    ta: "GPS செயல்படுகிறது",
    si: "GPS සක්‍රීයයි",
  },

  // Driver Flow
  corridorMatchingTitle: {
    en: "Corridor Freight Matching",
    ta: "பாதை சரக்கு பொருத்தம்",
    si: "මාර්ග භාණ්ඩ සම්බන්ධ කිරීම",
  },
  corridorMatchingDesc: {
    en: "Accept verified produce orders along your return route from Colombo back to the Central Highlands.",
    ta: "கொழும்பிலிருந்து மத்திய மலைநாடு திரும்பும் வழியில் உள்ள சரிபார்க்கப்பட்ட சுமை கோரிக்கைகளை ஏற்கவும்.",
    si: "කොළඹ සිට නැවත උඩරට බලා යන අතරතුර ඇති තහවුරු කළ භාණ්ඩ ඇණවුම් භාරගන්න.",
  },
  readyForReturnCargo: {
    en: "Ready for Return Cargo",
    ta: "மீள்-சுமைக்கு தயார்",
    si: "ආපසු ගමන් භාණ්ඩ සඳහා සූදානම්",
  },
  browseNewRequests: {
    en: "Browse New Requests",
    ta: "புதிய கோரிக்கைகளை பார்க்கவும்",
    si: "නව ඉල්ලීම් බලන්න",
  },
  vehicleFilter: {
    en: "Vehicle Filter",
    ta: "வாகன வடிகட்டி",
    si: "වාහන පෙරහන",
  },
  noMatchingJobs: {
    en: "No Matching Cargo Requests",
    ta: "பொருத்தமான சுமை கோரிக்கைகள் இல்லை",
    si: "ගැලපෙන භාණ්ඩ ඉල්ලීම් නොමැත",
  },
  noMatchingJobsDesc: {
    en: "All current cargo orders have been accepted. Check back soon for new return-trip requests!",
    ta: "தற்போதைய அனைத்து கோரிக்கைகளும் ஏற்கப்பட்டுள்ளன. புதிய கோரிக்கைகளுக்கு விரைவில் பார்க்கவும்!",
    si: "දැනට ඇති සියලුම ඇණවුම් භාරගෙන ඇත. නව ඉල්ලීම් සඳහා ඉක්මනින් පරීක්ෂා කරන්න!",
  },
  verifiedFreightVehicle: {
    en: "Verified Agricultural Freight Vehicle",
    ta: "சரிபார்க்கப்பட்ட விவசாய சரக்கு வாகனம்",
    si: "තහවුරු කළ කෘෂිකාර්මික ප්‍රවාහන වාහනය",
  },
  driverInCharge: {
    en: "Driver In-Charge",
    ta: "பொறுப்பான சாரதி",
    si: "භාරකාර රියදුරු",
  },
  contactPhone: {
    en: "Contact Phone",
    ta: "தொடர்பு தொலைபேசி",
    si: "දුරකථන අංකය",
  },
  drivingLicense: {
    en: "Driving License",
    ta: "சாரதி அனுமதிப்பத்திரம்",
    si: "රියදුරු බලපත්‍රය",
  },
  vehicleSpecsUpdated: {
    en: "Vehicle specifications and return routes updated successfully!",
    ta: "வாகன விவரங்கள் மற்றும் மீள்-பயண பாதைகள் வெற்றிகரமாக புதுப்பிக்கப்பட்டன!",
    si: "වාහන විස්තර සහ ආපසු මාර්ග සාර්ථකව යාවත්කාලීන කරන ලදී!",
  },
  editVehicleSpecs: {
    en: "Edit Vehicle Specifications",
    ta: "வாகன விவரங்களைத் திருத்துக",
    si: "වාහන පිරිවිතර සංස්කරණය",
  },
  vehicleModel: {
    en: "Vehicle Model",
    ta: "வாகன மாதிரி",
    si: "වාහන මාදිලිය",
  },
  saveChanges: {
    en: "Save Changes",
    ta: "மாற்றங்களைச் சேமிக்கவும்",
    si: "වෙනස්කම් සුරකින්න",
  },
  deliveredAndPaid: {
    en: "Delivered & Paid",
    ta: "விநியோகிக்கப்பட்டு செலுத்தப்பட்டது",
    si: "භාරදී ගෙවීම් ලබාගන්නා ලදී",
  },
  topRatedCarrier: {
    en: "Top Rated Carrier",
    ta: "உயர்தர போக்குவரத்து சேவை",
    si: "ඉහළම ශ්‍රේණිගත ප්‍රවාහකයා",
  },

  // Admin Flow
  systemOverviewOperations: {
    en: "System Overview & Operations",
    ta: "கணினி மேலோட்டம் மற்றும் செயல்பாடுகள்",
    si: "පද්ධති දළ විශ්ලේෂණය සහ මෙහෙයුම්",
  },
  last7Days: {
    en: "Last 7 Days",
    ta: "கடந்த 7 நாட்கள்",
    si: "පසුගිය දින 7",
  },
  last30Days: {
    en: "Last 30 Days",
    ta: "கடந்த 30 நாட்கள்",
    si: "පසුගිය දින 30",
  },
  realTimeFeed: {
    en: "Real-Time Feed",
    ta: "நிகழ்நேர ஊட்டம்",
    si: "සජීවී තොරතුරු",
  },
  totalRegistered: {
    en: "Total Registered",
    ta: "மொத்த பதிவு",
    si: "මුළු ලියාපදිංචි",
  },
  registeredDrivers: {
    en: "Registered Drivers",
    ta: "பதிவு செய்யப்பட்ட சாரதிகள்",
    si: "ලියාපදිංචි රියදුරන්",
  },
  suspend: {
    en: "Suspend",
    ta: "இடைநிறுத்து",
    si: "අත්හිටුවන්න",
  },
  activate: {
    en: "Activate",
    ta: "செயல்படுத்து",
    si: "සක්‍රීය කරන්න",
  },
  approve: {
    en: "Approve",
    ta: "அங்கீகரிக்கவும்",
    si: "අනුමත කරන්න",
  },
  farmerProfileTitle: {
    en: "Farmer Profile",
    ta: "விவசாயி சுயவிவரம்",
    si: "ගොවි පැතිකඩ",
  },
  farmerProfileSubtitle: {
    en: "Manage your personal agricultural details, farm locations, and language preference.",
    ta: "உங்கள் விவசாய விவரங்கள், பண்ணை இருப்பிடம் மற்றும் மொழி விருப்பத்தை நிர்வகிக்கவும்.",
    si: "ඔබගේ කෘෂිකාර්මික තොරතුරු, ගොවිපල පිහිටීම සහ භාෂා මනාපයන් කළමනාකරණය කරන්න.",
  },
  driverProfileTitle: {
    en: "Driver Profile",
    ta: "சாரதி சுயவிவரம்",
    si: "රියදුරු පැතිකඩ",
  },
  driverProfileSubtitle: {
    en: "Manage your personal driver identity, vehicle details, and language preference.",
    ta: "உங்கள் சாரதி அடையாளம், வாகன விவரங்கள் மற்றும் மொழி விருப்பத்தை நிர்வகிக்கவும்.",
    si: "ඔබගේ රියදුරු තොරතුරු, වාහන විස්තර සහ භාෂා මනාපයන් කළමනාකරණය කරන්න.",
  },
  verifiedProducer: {
    en: "Verified Producer",
    ta: "சரிபார்க்கப்பட்ட விவசாயி",
    si: "තහවුරු කළ නිෂ්පාදකයා",
  },
  verifiedDriver: {
    en: "Verified Driver",
    ta: "சரிபார்க்கப்பட்ட சாரதி",
    si: "තහවුරු කළ රියදුරු",
  },
  activeMember: {
    en: "Active Member",
    ta: "செயலில் உள்ள உறுப்பினர்",
    si: "ක්‍රියාකාරී සාමාජික",
  },
  personalFarmProfile: {
    en: "Personal Information & Farm Profile",
    ta: "தனிப்பட்ட தகவல்கள் & பண்ணை சுயவிவரம்",
    si: "පුද්ගලික තොරතුරු සහ ගොවිපල පැතිකඩ",
  },
  driverCredentialsSetup: {
    en: "Driver Credentials & Vehicle Setup",
    ta: "சாரதி சான்றுகள் & வாகன அமைப்பு",
    si: "රියදුරු සහතික සහ වාහන සැකසුම්",
  },
  farmLocationVillage: {
    en: "Farm Location & Village",
    ta: "பண்ணை அமைவிடம் & கிராமம்",
    si: "ගොවිපල පිහිටීම සහ ගම්මානය",
  },
  farmSize: {
    en: "Farm Size",
    ta: "பண்ணை அளவு",
    si: "ගොවිපල ප්‍රමාණය",
  },
  primaryCropsHarvested: {
    en: "Primary Crops Harvested",
    ta: "முக்கிய பயிர்கள்",
    si: "ප්‍රධාන වගා බෝග",
  },
  drivingLicenseNumber: {
    en: "Driving License Number",
    ta: "சாரதி அனுமதிப்பத்திர எண்",
    si: "රියදුරු බලපත්‍ර අංකය",
  },
  operatingCorridor: {
    en: "Operating Corridor",
    ta: "இயங்கும் பாதை",
    si: "ක්‍රියාත්මක වන මාර්ගය",
  },
  rating: {
    en: "Rating",
    ta: "மதிப்பீடு",
    si: "ශ්‍රේණිගත කිරීම",
  },
  trips: {
    en: "Trips",
    ta: "பயணங்கள்",
    si: "ගමන් වාර",
  },
};

// Insert into English, Tamil, and Sinhala blocks
let enBlock = '';
let taBlock = '';
let siBlock = '';

for (const [k, v] of Object.entries(additionalTranslations)) {
  enBlock += `    ${k}: ${JSON.stringify(v.en)},\n`;
  taBlock += `    ${k}: ${JSON.stringify(v.ta)},\n`;
  siBlock += `    ${k}: ${JSON.stringify(v.si)},\n`;
}

// Locate insert points before each closing brace
const enEnd = content.indexOf('  },\n\n  Tamil: {');
if (enEnd === -1) {
  console.error("Could not locate enEnd");
  process.exit(1);
}

content = content.slice(0, enEnd) + enBlock + content.slice(enEnd);

const taEnd = content.indexOf('  },\n\n  Sinhala: {');
if (taEnd === -1) {
  console.error("Could not locate taEnd");
  process.exit(1);
}

content = content.slice(0, taEnd) + taBlock + content.slice(taEnd);

const siEnd = content.indexOf('  },\n};');
if (siEnd === -1) {
  console.error("Could not locate siEnd");
  process.exit(1);
}

content = content.slice(0, siEnd) + siBlock + content.slice(siEnd);

// Add helper functions at the end of the file
const helperFunctions = `

export function getLocalizedStatus(status, language) {
  const t = translations[language] || translations.English;
  const map = {
    "In Transit": t.statusInTransit || "In Transit",
    "Matched": t.statusMatched || "Matched",
    "Accepted": t.statusAccepted || "Accepted",
    "Completed": t.statusCompleted || "Completed",
    "Pending": t.statusPending || "Pending",
    "Available": t.statusAvailable || "Available",
    "Approved": t.statusApproved || "Approved",
    "Suspended": t.statusSuspended || "Suspended",
    "Active": t.statusActive || "Active",
    "Inactive": t.statusInactive || "Inactive",
    "Cancelled": t.statusCancelled || "Cancelled",
  };
  return map[status] || status;
}

export function getLocalizedCargo(cargo, language) {
  const t = translations[language] || translations.English;
  const map = {
    "Cabbage": t.cargoCabbage || "Cabbage",
    "Carrot": t.cargoCarrot || "Carrot",
    "Potato": t.cargoPotato || "Potato",
    "Tomato": t.cargoTomato || "Tomato",
    "Leeks": t.cargoLeeks || "Leeks",
    "Beans": t.cargoBeans || "Beans",
    "Other Vegetables": t.cargoOtherProduce || "Other Produce",
  };
  return map[cargo] || cargo;
}

export function getLocalizedUnit(unit, language) {
  const t = translations[language] || translations.English;
  const map = {
    "Bags": t.unitBags || "Bags",
    "Boxes": t.unitBoxes || "Boxes",
    "Crates": t.unitCrates || "Crates",
    "Sacks": t.unitSacks || "Sacks",
    "Bundles": t.unitBundles || "Bundles",
  };
  return map[unit] || unit;
}
`;

content += helperFunctions;

fs.writeFileSync(filePath, content, 'utf8');
console.log("Successfully expanded translations with all new keys!");
