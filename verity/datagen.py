"""Synthetic training-data generator for Pakistani scam / phishing messages.

The generator is template based (English, Roman Urdu and Urdu script) with
random slot filling and realistic noise (typos, casing, emoji, missing
punctuation).  Templates are split *by template* into train and test pools, so
evaluation measures generalisation to unseen phrasings, not memorisation.

Real data can be added at any time: user feedback collected through the API is
merged into training by ``python -m verity retrain``.
"""
from __future__ import annotations

import random
import re

LABELS = [
    "legit",
    "prize_scam",
    "account_phishing",
    "otp_fraud",
    "job_scam",
    "investment_scam",
]
SCAM_LABELS = LABELS[1:]

BRANDS = {
    "Easypaisa": "easypaisa",
    "JazzCash": "jazzcash",
    "HBL": "hbl",
    "UBL": "ubl",
    "Meezan Bank": "meezanbank",
    "NADRA": "nadra",
    "BISP": "bisp",
    "FBR": "fbr",
    "Daraz": "daraz",
    "PTCL": "ptcl",
    "Allied Bank": "abl",
    "Telenor": "telenor",
}
OFFICIAL_URLS = [
    "easypaisa.com.pk", "jazzcash.com.pk", "hbl.com", "ubl.com.pk",
    "meezanbank.com", "nadra.gov.pk", "bisp.gov.pk", "fbr.gov.pk",
    "daraz.pk", "ptcl.com.pk",
]
BAD_URL_PATTERNS = [
    "bit.ly/{rnd}", "tinyurl.com/{rnd}", "cutt.ly/{rnd}", "rb.gy/{rnd}",
    "{b}-verify.xyz", "{b}-secure.top/login", "www.{b}-update.click",
    "{b}.account-check.info", "http://{b}-pk.online/{rnd}", "{b}-claim.site",
    "https://secure-{b}.tk/{rnd}", "{b}-support.icu",
]
AMOUNTS = [
    "Rs 5,000", "Rs 25,000", "Rs 50,000", "Rs 100,000", "Rs 1,000,000",
    "PKR 500,000", "Rs. 15000", "25 lakh", "5 lakh", "Rs 8,500", "Rs 2,50,000",
]
NAMES = ["Ali", "Ahmed", "Sara", "Usman", "Hina", "Bilal", "Fatima", "Hamza",
         "Ayesha", "Zain", "Kamran", "Noor"]
TIMES = ["3pm", "10 baje", "5:30", "11am", "subah 9 baje", "shaam 6 baje"]
DAYS = ["Monday", "kal", "Friday", "parson", "tomorrow", "Saturday"]

# ---------------------------------------------------------------------------
# Templates.  {b}=brand, {amt}=amount, {url}=link, {ph}=phone, {name}=person.
# ---------------------------------------------------------------------------
TEMPLATES: dict[str, list[str]] = {
    "legit": [
        "Your {b} transaction of {amt} to {name} was successful. Ref {ref}.",
        "Assalam o alaikum, meeting {day} {time} hai, please confirm kar dein.",
        "Bhai kal cricket match dekhne chalna hai? Sab dost aa rahe hain.",
        "Your Daraz order #{ref} has been shipped and will arrive in 3 days.",
        "Reminder: electricity bill due on the 15th. Pay through the official app or {off}.",
        "Never share your OTP with anyone. {b} will never ask for your PIN or password.",
        "Aap ka {b} account statement tayar hai, app mein dekh sakte hain.",
        "Your OTP is {otp}. Do not share it with anyone. Valid for 5 minutes. - {b}",
        "Urgent: office meeting {day} {time} par shift ho gayi hai, please note karein.",
        "Ammi ne kaha hai ke aaj raat khana ghar par khana hai, jaldi aa jao.",
        "Hi {name}, project report kal tak submit karni hai. Notes shared drive mein hain.",
        "Thank you for visiting {b}. Your feedback matters. Visit {off} for more info.",
        "Your appointment is confirmed for {day} at {time}. Reply C to cancel.",
        "Package delivered to your address. Rating dene ke liye shukriya, {name}.",
        "Eid Mubarak! Allah aap ko aur aap ke ghar walon ko khushiyan de.",
        "Salary of {amt} has been credited to your {b} account. Balance available in the app.",
        "Class kal subah {time} shuru hogi, assignment lana mat bhoolna.",
        "آپ کا آرڈر روانہ کر دیا گیا ہے، شکریہ۔",
        "کل میٹنگ ہے، براہ کرم وقت پر پہنچیں۔",
        "Warning: scammers are impersonating {b}. Report suspicious calls on the official helpline.",
        "Your {b} bill of {amt} is due on {day}. Pay via the official app or visit {off}.",
        "Dear customer, your {b} account balance is {amt}. For help call our official helpline.",
        "Aap ka {b} parcel kal deliver ho ga, rider ka number {ph} hai.",
        "Hi {name}, kal ke match ka plan kya hai? {time} par ground pe milte hain.",
        "Your verification code is {otp}. Never share this code. {b} staff will never ask for it.",
        "Account alert: {amt} debited from your {b} account at an ATM. If this was not you, visit a branch.",
        "Bhai thori der mein call karta hun, abhi meeting mein hun.",
        "Congratulations {name} on your new job! Party kab de rahe ho?",
        "Your {b} app has a new update. Download it from the official Play Store or App Store.",
        "Reminder: tax return deadline is near. File through the official portal {off}.",
        "Jumma Mubarak! Allah aap ki dua qabool farmaye.",
        "Reply YES to confirm your {b} appointment on {day} at {time}.",
        "Aap ka {b} ka mahana bill {amt} generate ho gaya hai, last date {day} hai.",
        "Exam result kal ayega, sab ko best of luck. Result {b} portal par bhi milega.",
        "Meeting link: your Zoom call starts at {time}. Please join on time.",
        "Hamari company mein hiring ka process {day} ko shuru ho ga, interview official email se bheja jaye ga.",
    ],
    "prize_scam": [
        "Congratulations! You have won {amt} in the {b} lucky draw. Claim now: {url}",
        "Mubarak ho! Aap ka {b} inaam {amt} nikla hai. Claim karne ke liye {ph} par call karein.",
        "BISP {amt} registration open, apna CNIC bhej kar rakam hasil karein {url}",
        "You are the lucky winner of a brand new car! Send your CNIC and pay delivery fee to claim.",
        "Jeeto Pakistan inaam: aap ke number ne {amt} jeet liye hain. Abhi {url} par claim karein.",
        "Dear customer, your number was selected for {amt} cash prize. Reply with name and CNIC.",
        "Aap ka mobile number lucky draw mein select hua hai. {amt} lene ke liye processing fee jama karwayein.",
        "WINNER! {b} anniversary gift {amt}. Offer expires today, click {url}",
        "Aap ne iPhone 15 jeet liya hai! Delivery charges Easypaisa kar dein aur {ph} par WhatsApp karein.",
        "Government relief fund {amt} approved for you. Verify details to receive: {url}",
        "Ehsaas program ki taraf se {amt} manzoor hue hain, CNIC aur account number bhejein {ph}.",
        "Claim your free {b} reward points worth {amt} before midnight {url}",
        "آپ نے انعام جیت لیا ہے! رقم حاصل کرنے کے لیے فوری رابطہ کریں {ph}",
        "Lucky customer! You won {amt}. To release prize send tax amount first. Contact {ph}",
        "Aap ka number {b} ke bumper inaam mein shamil hai, {amt} jeetne ke liye {ph} par rabta karein.",
        "Special offer: win a motorcycle! Just send your CNIC photo to {ph} to enter the draw.",
        "PM Youth Loan scheme {amt} approved. Apply today at {url}",
        "Winner announcement: {name}, you have been chosen for {amt}. Pay courier charges to receive your gift.",
        "Free {amt} credit for every {b} user. Hurry, limited time, tap {url}",
        "Aap ke CNIC par {amt} ki imdad manzoor ho gayi hai. Wasooli ke liye {ph} par SMS karein.",
        "Congrats! Your SIM won the jackpot, call {ph} now to claim your reward.",
        "Benazir Income Support: nayi qist {amt} jari, dobara registration karwayein {url}",
    ],
    "account_phishing": [
        "Your {b} account has been suspended. Verify immediately at {url}",
        "Aap ka {b} account block ho jaye ga. Abhi verify karein {url}",
        "Unusual login detected on your account. Confirm your password here: {url}",
        "NADRA: aap ka CNIC expire ho gaya hai, update karein {url} warna sim block ho gi.",
        "Security alert: your {b} account will be closed in 24 hours unless you update your details {url}",
        "Dear user, your SIM will be blocked today. Biometric verification required: {url}",
        "{b} ne aap ka account limit kar diya hai. Login karke KYC mukammal karein {url}",
        "Your card has been locked due to suspicious activity. Click {url} to unlock now.",
        "FBR notice: tax refund {amt} pending. Enter bank details at {url} to receive.",
        "Aap ke account se ghair mamooli activity hui hai. Fori taur par password reset karein {url}",
        "Final warning: verify your {b} account now or lose access permanently {url}",
        "Your Daraz account is on hold. Re-enter card number and CVV at {url}",
        "آپ کا اکاؤنٹ بند ہو جائے گا، فوری تصدیق کریں {url}",
        "Mobile number biometric verification fail ho gayi hai, sim block hone se bachne ke liye {url} par jayen.",
        "Your parcel is held at customs. Pay the clearance fee via {url} to release it.",
        "{b} alert: new device login from Dubai. If not you, secure your account at {url}",
        "Aap ki {b} app expire ho gayi hai, nayi app download karein {url}",
        "Your electricity bill is overdue, supply will be cut tonight. Pay now: {url}",
        "Account update required: submit CNIC and card details at {url} to avoid closure.",
        "Aap ka {b} wallet limit exceed ho gaya hai, limit barhane ke liye login karein {url}",
        "Dear {name}, your {b} KYC is incomplete. Complete it today at {url}",
        "Traffic e-challan of {amt} issued on your vehicle. Pay online to avoid penalty {url}",
    ],
    "otp_fraud": [
        "Main {b} head office se bol raha hun, aap ke number par code aya hai wo bata dein.",
        "Please share the 6-digit code sent to you to reverse the wrong transfer of {amt}.",
        "Bhai ghalti se {amt} aap ke account mein chale gaye hain, wapas bhej dein aur code bata dein.",
        "Aap ka {b} account band ho raha hai, OTP share karein warna account freeze ho jaye ga.",
        "This is {b} customer care. For verification please tell us your PIN and the OTP you just received.",
        "Sir main bank se bol raha hun, aap ka ATM card block hai, card number aur pin bata dein.",
        "Aap ke {b} account mein {amt} aye hain, unhe release karne ke liye 4 digit code forward karein.",
        "Urgent! Send me the verification code you received, I sent it to you by mistake.",
        "Hum {b} ki taraf se call kar rahe hain, aap ka pin code verify karna hai, jaldi bata dein.",
        "Apna CNIC aur OTP bhej dein taake aap ki rakam transfer ho sake.",
        "Madam aap ke number par ek SMS aya hai us ka code mujhe bata dein, system update ho raha hai.",
        "Tell me your {b} PIN right now to stop the unauthorised transaction of {amt}.",
        "کوڈ بتائیں جو آپ کو ابھی موصول ہوا ہے، ورنہ آپ کا اکاؤنٹ بند ہو جائے گا۔",
        "Mera {b} number ghalat transfer ho gaya, bas jo code aya hai wo bhej do plz.",
        "Hello, I am calling from {b} security. We need the 6 digit code that just arrived on your phone.",
        "Aap ka ATM pin change karna hai, purana pin aur naya pin bata dein, main bank manager hun.",
        "Bhai mera whatsapp ban ho gaya, tumhare number par code aya hoga wo forward kar do.",
        "Aap ki {amt} ki refund process karni hai, bas card ke peeche wala CVV bata dein.",
        "Sir verification ke liye aap ka CNIC number aur account ka pin chahiye, jaldi bataein.",
        "To cancel the suspicious transaction of {amt}, please read out the OTP we just sent.",
        "Aap ke {b} account par lottery aayi hai, release karne ke liye OTP bhejein.",
        "Main aap ka dost bol raha hun, number badal gaya hai, aap ke phone par jo code aya wo bhej dein.",
    ],
    "job_scam": [
        "Earn {amt} daily from home! No experience needed. WhatsApp {ph}",
        "Ghar baithay online kaam karein, roz {amt} kamayein, registration fee jama karwayein {ph}",
        "Urgent hiring: data entry job, salary {amt}. Pay security deposit first to confirm your seat.",
        "Part time job: like YouTube videos and earn {amt} per day. Join our group {url}",
        "Daraz online job offer, bina tajurbe ke {amt} mahana. Abhi apply karein {ph}",
        "Dubai visa job ready! Salary {amt}. Advance payment {amt} to confirm, contact {ph}",
        "Work from home typing job, weekly payment guaranteed. Joining fee Rs 1500 only. {url}",
        "Hiring 50 people for Amazon freelance project. Send CNIC copy and first month fee to {ph}",
        "Aap ke liye ghar se kaam ka mauqa, instant payment Easypaisa mein. Sirf {ph} par message karein.",
        "Join our team and earn {amt} per week by sharing posts. Limited seats, register {url}",
        "Foreign company ko online workers chahiye, training fee {amt}, guaranteed job. Call {ph}",
        "گھر بیٹھے کمائیں {amt} روزانہ، رجسٹریشن فیس بھیجیں {ph}",
        "Need 20 girls and boys for online work, daily pay {amt}. Message {ph} on WhatsApp.",
        "Data entry operators required, no interview, sirf registration fee dein aur kaam shuru karein {ph}",
        "Easy task job: subscribe channels and get paid {amt} instantly. Join telegram {url}",
        "Visa processing complete! Aap ki job pakki hai, bas medical fee {amt} bhej dein.",
        "Ghar baithe parcel packing ka kaam, salary {amt}. Pehle form fee jama karwayein {ph}",
        "Online earning app: invite friends, earn {amt} daily. Unlock your account with a small deposit {url}",
        "Apply for Saudi jobs now, no experience needed, pay agent fee {amt} to confirm. Call {ph}",
        "Earn {amt} monthly as an Amazon product reviewer. Starter kit fee required. {url}",
    ],
    "investment_scam": [
        "Double your money in 7 days guaranteed! Invest {amt} in crypto, join {url}",
        "Forex trading signals 100% profit guaranteed, ghar baithe lakhon kamayein {ph}",
        "Apni rakam double karein sirf 7 din mein, guaranteed munafa. Abhi invest karein {url}",
        "Exclusive crypto pool, risk free returns of 40% weekly. Deposit {amt} to start {url}",
        "Bitcoin mining plan: {amt} lagayein aur har hafte pakka munafa hasil karein {ph}",
        "Join our VIP trading group, our members made {amt} in one week. Limited spots {url}",
        "Committee scheme: sirf {amt} jama karein aur 3 mahine mein dugni rakam wapas pa lein {ph}",
        "Insider tip: this coin will 10x tomorrow. Send {amt} to our wallet before it is too late.",
        "Zero risk investment, daily profit 5%. Pehle deposit karein phir withdraw karein {url}",
        "Aap ki {amt} ki investment ko hum 30 din mein 3 guna kar denge, 100% guarantee {ph}",
        "Binary options expert signals, guaranteed win every trade. Register {url}",
        "یقینی منافع، اپنی رقم دگنی کریں صرف سات دن میں {ph}",
        "Our AI trading bot gives 15% daily returns. Deposit {amt} today and withdraw anytime {url}",
        "Plot file ya gold mein invest karein, 3 mahine mein paisa dugna, 100% pakka {ph}",
        "Join our crypto airdrop, connect your wallet to claim free tokens and profit {url}",
        "Aap ke {amt} se hum har mahine {amt} munafa den ge, guarantee ke saath. Call {ph}",
        "Limited slots! Invest {amt} in our forex fund, daily payouts, no risk. WhatsApp {ph}",
        "Network marketing: apni team banayein, har member par commission aur dugni investment {url}",
        "Elon Musk giveaway: send 0.1 BTC and receive 0.2 BTC back instantly {url}",
        "Lagayein {amt} aur payein har hafte pakka profit, hazaron log kama chuke hain {ph}",
    ],
}

# ---------------------------------------------------------------------------
# Extra, much more varied everyday messages. Real users send mostly normal messages
# (family, friends, work, study, genuine bank / delivery alerts), so the model must
# see plenty of them or it will treat anything unfamiliar as a scam.
# ---------------------------------------------------------------------------
LEGIT_EXTRA = [
    # casual chat, Roman Urdu
    "{greet} kya haal hain? {day} ko {place} chalte hain?",
    "{greet} {day} ko {event} {time} par hai, time par pohanch jana",
    "{relative} ne kaha hai ke aate hue {errand}",
    "{relative} ki tabiyat ab kaisi hai? doctor ne kya kaha?",
    "{greet} {subject} ka {event} {day} ko hai, {thing} share kar do please",
    "{greet} mujhe {amt} udhaar chahiye, mahine ke aakhir mein wapas kar dunga",
    "Maine {amt} bhej diye hain, {bank} mein check kar lena",
    "{greet} wo {thing} bhej do jo kal tum ne bheja tha, mil nahi raha",
    "{greet} {thing} bata do, mera {item} connect nahi ho raha",
    "{greet} kahan ho? sab {place} mein tumhara intezar kar rahe hain",
    "{greet} main abhi {place} mein hun, thori der mein call karta hun",
    "Shukriya {greet}, tum ne bohat madad ki",
    "{greet} kal {place} aa jao, sab dost aa rahe hain",
    "{subject} ka paper {day} ko hai, preparation kaisi chal rahi hai?",
    "Mubarak ho {name}! Tumhari team ne {event} jeet liya",
    "{greet} meri {item} {place} mein reh gayi hai, kisi ne dekhi hai?",
    "{greet} aaj raat khane mein kya bana hai? mujhe bhook lagi hai",
    "{greet} {event} {time} baje se shift ho gayi hai, sab ko bata dein",
    "Aaj ka mausam bohat acha hai, chalo {place} chalte hain",
    "{name} tum ne {thing} submit kar di? Sir ne {day} ko poocha tha",
    "Allah hafiz, kal milte hain. Apna khayal rakhna",
    "{greet} gaari ka tel khatam ho gaya hai, kahan ho tum?",
    "Aap ka kaam bohat acha tha {name}, shabash!",
    "{greet} meri {item} theek karwa di? kitne paise lage?",
    "Kal {place} mein dawat hai, {time} par aa jana",
    "Mubarak ho, {name} ki shaadi {day} ko hai, aap sab ki dawat hai",
    "Jumma Mubarak! Allah sab ki dua qabool farmaye",
    "Eid ka chand nazar aa gaya, sab ko Eid Mubarak",
    "{greet} {thing} dekh lena, kuch ghalti ho to bata dena",
    "{name} ne bataya ke {event} {day} ko {time} par hai, tum aa rahe ho?",
    "{greet} paisay nahi hain abhi, {day} ko de dunga, maaf karna",
    "Mere phone ka bill is mahine bohat aa gaya hai, check karna padega",
    "{greet} bohat bhook lagi hai, {place} se kuch le aao",
    "Beta {errand}, aur jaldi ghar aa jana",
    "{greet} aaj office mein bohat kaam tha, thak gaya hun",
    "Dua karna {name}, kal mera {event} hai",
    "{greet} kya tum ne {subject} ka {thing} dekha? samajh nahi aa raha",
    # casual chat, English
    "Congratulations {name} on your promotion, well deserved",
    "{greet} thanks for the help yesterday, I really appreciate it",
    "Are you coming to the {place} {day}? Everyone is going",
    "Please share the {thing} when you get a chance, I need it for {subject}",
    "Can you send me {amt} for the groceries? I will return it on {day}",
    "Sorry I missed your call, I was at the {place}. Will call you back",
    "The {event} is rescheduled to {day} at {time}. Please confirm your availability",
    "Please find the attached {thing}. Let me know if you have any questions",
    "Good morning team, the {event} starts at {time} today",
    "Reminder: {event} {day} at {time}. Please bring your CNIC",
    "Hi {name}, what is the WiFi password here? My phone cannot connect",
    "Thanks {name}! The {item} arrived safely",
    "Happy birthday {name}! Hope you have a wonderful year ahead",
    "I will be late today, stuck in traffic near the {place}",
    "Dinner at my place on {day}, {time}. Come with the family",
    "Did you finish the {subject} {thing}? The teacher asked about it",
    "Congratulations! Your result is out, you passed {subject} with good marks",
    "Wishing you and your family a very happy Eid",
    "Let me know when you reach the {place}, I will pick you up",
    "Great job on the {event}, the whole team is proud of you",
    "Could you send me the link to the {event}? I cannot find it",
    # Urdu script chat
    "السلام علیکم، کیا حال ہے؟ کل ملتے ہیں",
    "امی نے کہا ہے کہ آتے ہوئے دودھ لے آنا",
    "میٹنگ کل صبح دس بجے ہے، وقت پر پہنچ جانا",
    "شکریہ بھائی، آپ نے بہت مدد کی",
    "عید مبارک! اللہ سب کی دعائیں قبول فرمائے",
    "آج رات کھانے پر گھر آ جانا",
    "مبارک ہو، آپ کی ٹیم جیت گئی",
    # genuine bank / wallet / shop alerts (no link, no request)
    "Dear customer, {amt} has been debited from your account ending {acct} at {merchant} on {day}.",
    "{bank}: {amt} has been credited to your account ending {acct}. Thank you for banking with us.",
    "Your {bank} transfer of {amt} to {name} was successful. Ref {ref}.",
    "Salary of {amt} has been credited to your {bank} account. Thank you for banking with us.",
    "Your {merchant} order #{ref} has been delivered. Thank you for shopping with us.",
    "Order #{ref} confirmed. Estimated delivery {n} to {n2} working days.",
    "Your {courier} parcel {ref} is out for delivery. The rider will call you shortly.",
    "Your {courier} shipment {ref} has been dispatched and will reach you within {n} days. Track at {off}",
    "Thank you for contacting {bank}. Your complaint number is {ref}. We will resolve it within 48 hours.",
    "Your OTP for login is {otp}. Do not share this code with anyone. It expires in 5 minutes.",
    "{otp} is your verification code for {merchant}. Never share it with anyone.",
    "Your {bank} OTP is {otp}. {bank} staff will never ask you for it.",
    "Never share your PIN or OTP with anyone. {bank} will never ask for it.",
    "Warning: fraudsters are sending fake prize messages. Do not click unknown links.",
    "Beware of scam calls pretending to be from {bank}. Report them to the official helpline.",
    "Your {bank} account statement for the month is ready. Log in to the official app to view it.",
    "Your electricity bill is {amt}. Last date is {day}. Pay through the official app or your bank.",
    "Your internet package expires {day}. Recharge from the official app to continue.",
    "Your appointment with Dr. {name} is confirmed for {day} at {time}.",
    "Reminder: dentist appointment {day} at {time}. Reply YES to confirm.",
    "Dear student, your exam roll number slip is available on the university portal.",
    "Dear parents, the school will remain closed on {day} due to the holiday.",
    "Your flight to {place} departs {day} at {time}. Please arrive 3 hours early.",
    "Your ride with {merchant} is arriving in {n} minutes. Driver {name} is on the way.",
    "Your {merchant} subscription has been renewed. Thank you for staying with us.",
    "Dear customer, your {bank} debit card ending {acct} has been dispatched. Please collect it from the branch.",
    "Hi, this is {name} from HR. Your joining date is {day}. Please report at {time}.",
    "Your interview is scheduled {day} at {time}. Please bring your original documents.",
    "Your complaint has been registered. Reference number {ref}. Thank you for your patience.",
    "Your gas bill of {amt} is due on {day}. Kindly pay before the due date at any {bank} branch.",
    "Your {bank} credit card statement of {amt} is due {day}. Pay in the official app.",
    "Aap ka {merchant} ka order {ref} deliver ho gaya hai. Humein chunne ka shukriya.",
    "{bank}: aap ke account se {amt} {merchant} par kate gaye hain. Shukriya.",
    "Aap ke account mein {amt} jama ho gaye hain. {bank} ka intikhab karne ka shukriya.",
    "Aap ka bijli ka bill {amt} hai, aakhri tareekh {day} hai. Official app se ada karein.",
    # genuine verification codes and telecom notices
    "Use code {otp} to verify your {merchant} account. Don't share this with anyone.",
    "Your {merchant} login code is {otp}. Do not share it with anyone, our staff never asks for it.",
    "{otp} is your {bank} security code. It is valid for 10 minutes.",
    "Your {telco} {n}G bundle is activated. Valid till {day}.",
    "{telco}: your package has been subscribed successfully. Dial *{n}{n2}# to check your balance.",
    "{telco}: you have consumed 90% of your data. Subscribe to a new bundle from the official app.",
    "Dear customer, your {telco} package expires today. Please recharge to continue using our services.",
    # everyday money talk between people (not scams)
    "Can you send me your {bank} account number? I want to transfer {amt} for the rent",
    "{greet} apna account number bhej do, main {amt} transfer kar deta hun",
    "Please share your bank account details so accounts can process your salary on {day}",
    "{greet} {amt} ka kiraya {day} tak bhej dena, shukriya",
    "I have transferred {amt} to your {bank} account, please confirm when you receive it",
    "Bhai kal tak {amt} wapas kar dena, mujhe bill bharna hai",
]
SCAM_EXTRA = {
    "prize_scam": [
        "Aap ne {item} jeeta hai. Delivery ke liye sirf {amt} tax {b} karein {ph}",
        "{b} ki taraf se {amt} ka bonus aap ke naam hai. Apna CNIC number bhej kar wasool karein.",
        "Free {amt} recharge for all {b} users! Hurry up, offer ends tonight: {url}",
        "Aap ka mobile number {b} lucky draw mein {amt} jeet gaya hai, prize lene ke liye {ph} par WhatsApp karein.",
        "Government scheme: aap ko {amt} imdad milegi. Registration karein {url}",
    ],
    "account_phishing": [
        "{b}: Aap ka CNIC block hone wala hai. Verification ke liye {ph} par call karein ya link kholein {url}",
        "{b} Alert: Unusual activity detected on your account. Confirm your identity at {url} or account will be blocked.",
        "{b}: your card has been suspended. Update your details immediately: {url}",
        "Aap ke {b} account se {amt} nikalne ki koshish hui hai. Cancel karne ke liye abhi login karein: {url}",
        "Aap ka connection aaj raat kat jaye ga, bill fori ada karein is link par: {url}",
        "Aap ka {b} wallet lock ho gaya hai. Unlock karne ke liye apna login aur PIN yahan daalein: {url}",
        "{b}: your account is restricted. Re-activate it within 24 hours at {url}",
    ],
    "otp_fraud": [
        "Your account will be closed. To stop this, reply with the code sent to your phone.",
        "Sir {b} se bol raha hun, system mein masla hai, jo code aya hai wo mujhe bata dein.",
        "Aap ka {b} pin aur card number bata dein taake hum account unblock kar sakein.",
        "Madam {b} security check ke liye apna password aur OTP bataiye.",
        "Bhai mera number band ho gaya hai, tumhare paas jo code aya wo mujhe bhej do.",
        "Sorry, I typed your number by mistake and a code went to your phone. Please read it out to me urgently.",
    ],
    "job_scam": [
        "Part time earning: {n} ghante kaam, {amt} rozana. Pehle registration karwayein {ph}",
        "Hiring ad clickers, 100 clicks = {amt}. Joining fee {amt} only, join now {url}",
        "Aap ka CV select ho gaya hai! Joining ke liye {amt} uniform aur ID card charges pehle jama karwayein.",
        "Congratulations, you are selected for the job! Pay {amt} for training and ID card to confirm your joining.",
        "Visa tayyar hai, job pakki. Bas {amt} agent fee bhejein {ph} aur kaam par jayein.",
    ],
    "investment_scam": [
        "Insider information: {b} ka share kal double ho jaye ga, abhi paise lagayein {ph}",
        "Invest {amt} in our scheme and receive triple the amount next month. Guaranteed. {ph}",
    ],
}
TEMPLATES["legit"].extend(LEGIT_EXTRA)
for _label, _items in SCAM_EXTRA.items():
    TEMPLATES[_label].extend(_items)

GREETS = ["Assalam o alaikum", "Salam", "Hello bhai", "Yaar", "Bhai", "Bhaijaan", "Baji", "Aapi", "Sir", "Madam",
          "Dost", "Hi", "Hey", "", ""]
PLACES = ["market", "mall", "park", "ground", "restaurant", "university", "office", "airport", "station", "cinema",
          "hospital", "masjid", "shaadi hall", "bazaar"]
RELATIVES = ["Ammi", "Abbu", "Bhai", "Baji", "Nani", "Dada ji", "Khala", "Chacha", "Mamu", "Aapi"]
ERRANDS = ["doodh aur anday le aana", "roti le aana", "dawai lete aana", "gaari wash karwa lena", "bijli ka bill jama kar dena",
           "sabzi le aana", "bachon ko school se utha lena", "ghar ki chabi le jana", "paani ka bill dekh lena"]
SUBJECTS = ["Maths", "Physics", "English", "Chemistry", "Computer", "Islamiat", "Urdu", "Biology", "Statistics"]
EVENTS = ["meeting", "interview", "lecture", "presentation", "viva", "class", "test", "workshop", "seminar", "dawat", "match"]
THINGS = ["notes", "assignment", "photo", "video", "address", "number", "file", "report", "slides", "location", "recipe",
          "timetable", "WiFi password", "Netflix password", "link"]
ITEMS = ["laptop", "mobile", "charger", "kitab", "kapre", "gaari", "bag", "headphones", "tickets", "motorcycle"]
MERCHANTS = ["Naheed Supermarket", "Imtiaz Store", "Daraz", "Foodpanda", "Careem", "Metro", "Al-Fatah", "Hyperstar",
             "PSO Petrol Pump", "Shell", "Khaadi", "Sapphire", "Rainbow Pharmacy", "Uber", "Netflix"]
BANKS = ["HBL", "UBL", "Meezan Bank", "Allied Bank", "MCB", "Bank Alfalah", "Faysal Bank", "Askari Bank", "Easypaisa", "JazzCash", "NayaPay"]
TELCOS = ["Jazz", "Zong", "Telenor", "Ufone", "SCOM"]
COURIERS = ["TCS", "Leopards", "M&P", "Trax", "PostEx", "Daraz Express", "BlueEx"]
SPELLING = {  # common Roman Urdu spelling variants, applied randomly to teach the model that spelling is not standard
    "nahi": ["nhi", "nahin", "nai"], "hai": ["hy", "he", "hn"], "hain": ["hn", "hen"], "aap": ["ap", "app"],
    "karein": ["karen", "kren", "krein"], "kar": ["kr"], "bhai": ["bro", "bhaii", "bhae"], "mein": ["me", "men"],
    "abhi": ["abi", "abhe"], "bata": ["bta", "batao"], "dein": ["den", "dain"], "kya": ["kia", "kiya"],
    "ghalti": ["galti"], "account": ["acount", "akaunt"], "verify": ["verfy", "verifi"], "jaldi": ["jldi", "jaldee"],
    "rakam": ["raqam"], "paisay": ["paise", "pese"], "kal": ["kl"], "please": ["plz", "pls"],
}

GREETINGS = ["Assalam o alaikum", "Dear customer,", "Dear user,", "Hello,",
             "Salam", "Attention:", "Alert!", "Sir/Madam,"]
EMOJI = ["🎉", "💰", "⚠️", "🔥", "📱", "✅", "🙏", "🚨"]


def _rnd_token(r: random.Random) -> str:
    return "".join(r.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(r.randint(4, 7)))


def _phone(r: random.Random) -> str:
    prefix = r.choice(["0300", "0301", "0312", "0333", "0345", "0321", "0306"])
    num = "".join(r.choice("0123456789") for _ in range(7))
    return f"{prefix}-{num}" if r.random() < 0.6 else f"{prefix}{num}"


def _slots(r: random.Random) -> dict[str, str]:
    brand, slug = r.choice(list(BRANDS.items()))
    pattern = r.choice(BAD_URL_PATTERNS)
    return {
        "b": brand,
        "amt": r.choice(AMOUNTS),
        "name": r.choice(NAMES),
        "time": r.choice(TIMES),
        "day": r.choice(DAYS),
        "ref": "".join(r.choice("0123456789") for _ in range(r.randint(6, 10))),
        "otp": "".join(r.choice("0123456789") for _ in range(r.choice([4, 6]))),
        "ph": _phone(r),
        "url": pattern.format(b=slug, rnd=_rnd_token(r)),
        "off": r.choice(OFFICIAL_URLS),
        "greet": r.choice(GREETS), "place": r.choice(PLACES), "relative": r.choice(RELATIVES),
        "errand": r.choice(ERRANDS), "subject": r.choice(SUBJECTS), "event": r.choice(EVENTS),
        "thing": r.choice(THINGS), "item": r.choice(ITEMS), "merchant": r.choice(MERCHANTS),
        "bank": r.choice(BANKS), "courier": r.choice(COURIERS), "telco": r.choice(TELCOS),
        "acct": "".join(r.choice("0123456789") for _ in range(4)),
        "n": str(r.randint(2, 5)), "n2": str(r.randint(6, 9)),
    }


def _spelling(text: str, r: random.Random) -> str:
    """Randomly swap common words for their usual Roman Urdu / texting spellings."""
    if r.random() > 0.45:
        return text
    words = text.split(" ")
    for i, w in enumerate(words):
        core = w.lower().strip(".,!?:")
        if core in SPELLING and r.random() < 0.5:
            words[i] = w.lower().replace(core, r.choice(SPELLING[core]))
    return " ".join(words)


def _noise(text: str, r: random.Random) -> str:
    text = _spelling(text, r)
    if r.random() < 0.35:
        text = r.choice(GREETINGS) + " " + text
    if r.random() < 0.25:
        text = text.lower()
    elif r.random() < 0.05:
        text = text.upper()
    if r.random() < 0.15:
        text = text.replace(",", "").replace(".", "").replace("!", "")
    if r.random() < 0.25:
        words = text.split(" ")
        i = r.randrange(len(words))
        w = words[i]
        if len(w) > 3 and "/" not in w and "." not in w:
            j = r.randrange(len(w) - 1)
            words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
        text = " ".join(words)
    if r.random() < 0.15:
        text = text + " " + r.choice(EMOJI)
    return text


def split_templates(label: str, split: str) -> list[str]:
    """Every 4th template is held out for the test split."""
    items = TEMPLATES[label]
    if split == "test":
        return [t for i, t in enumerate(items) if i % 4 == 3]
    return [t for i, t in enumerate(items) if i % 4 != 3]


def generate(per_class: int = 400, split: str = "train", seed: int = 7,
             legit_multiplier: float = 3.0) -> list[tuple[str, str]]:
    """Return a shuffled list of ``(text, label)`` pairs."""
    r = random.Random(f"{seed}-{split}")
    rows: list[tuple[str, str]] = []
    for label in LABELS:
        pool = split_templates(label, split)
        n = int(per_class * (legit_multiplier if label == "legit" else 1))
        for _ in range(n):
            text = r.choice(pool).format_map(_slots(r))
            text = re.sub(r"\s+", " ", text).strip()  # an empty {greet} leaves extra spaces
            rows.append((_noise(text, r), label))
    r.shuffle(rows)
    return rows
