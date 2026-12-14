"""Hand-written, realistic evaluation messages (NOT generated from training templates).

The model is trained on generated templates, so scores on those templates say little about
real messages. These two sets are written by hand in the style of real Pakistani SMS and
WhatsApp messages, with deliberately hard cases (genuine bank alerts, genuine OTP delivery,
family asking for money, scammers using many different wordings).

* ``DEV``   : used while improving the system (guides data and rule changes).
* ``FINAL`` : written afterwards and looked at only once, so its score is not tuned.

Run:  python -m verity realistic
"""
from __future__ import annotations

# Score on each fresh set at the moment it was first looked at, BEFORE any fix was made for it.
# These are the honest, untuned numbers; the sets are no longer independent afterwards because
# every miss was analysed and fixed. (correct, total)
FIRST_LOOK = {"FINAL": (93, 95), "FINAL2": (57, 60), "FINAL3": (39, 40)}
FIRST_LOOK_CORRECT = sum(c for c, _ in FIRST_LOOK.values())
FIRST_LOOK_TOTAL = sum(t for _, t in FIRST_LOOK.values())

L, PR, AP, OT, JB, IV = ("legit", "prize_scam", "account_phishing", "otp_fraud", "job_scam", "investment_scam")

DEV: list[tuple[str, str]] = [
    # ---------------- legitimate ----------------
    ("Assalam o alaikum bhai, kya haal hain? kal ka plan kya hai?", L),
    ("Ammi keh rahi hain ke aate hue doodh aur anday le aana", L),
    ("Meeting 3 baje se 4 baje shift ho gayi hai, please sab ko inform kar dein", L),
    ("Bhai assignment ka deadline kab hai? mujhe date yaad nahi", L),
    ("Your Daraz order #4821937 has been delivered. Thank you for shopping with us.", L),
    ("Dear customer, Rs 2,500 has been debited from your account ending 4471 at Naheed Supermarket on 12-Dec.", L),
    ("Your OTP for login is 582913. Do not share this code with anyone. It expires in 5 minutes.", L),
    ("Mubarak ho! Tumhari team ne match jeet liya, kamaal kar diya", L),
    ("Interview kal subah 10 baje hai, apna CV aur CNIC ki copy saath le aana", L),
    ("Please find the attached report. Let me know if you have any questions.", L),
    ("Raat ko biryani bana rahi hun, sab ghar aa jana", L),
    ("Your electricity bill for November is Rs 6,840. Last date is 20 Dec. Pay via the official app.", L),
    ("Happy birthday yaar! Allah tumhein lambi umar de, party kab hai?", L),
    ("Sir, aaj ki class cancel ho gayi hai, next week lecture hoga", L),
    ("Your parcel is out for delivery. Rider will call you shortly. Track at tcs.com.pk", L),
    ("Bhai mujhe 5000 udhaar chahiye, salary ke baad wapas kar dunga", L),
    ("Never share your PIN or OTP with anyone. Meezan Bank will never ask for it.", L),
    ("Abbu ki tabiyat kaisi hai ab? doctor ne kya kaha?", L),
    ("Reminder: dentist appointment tomorrow at 5 pm. Reply YES to confirm.", L),
    ("Tumne wo project submit kar diya? Sir ne aaj poocha tha", L),
    ("Salary of Rs 85,000 has been credited to your account. Thank you for banking with HBL.", L),
    ("Eid Mubarak! Allah aap ki saari duayein qabool kare", L),
    ("Kal ke paper ki preparation kaisi hai? notes share kar do please", L),
    ("Your internet package expires tomorrow. Recharge from the Jazz World app to continue.", L),
    ("Bhai jaldi aa jao, sab tumhara wait kar rahe hain", L),
    ("Congratulations on your promotion! Well deserved.", L),
    ("Friday ko cricket match hai, ground booking kar di hai, sab aa jana", L),
    ("Your account statement for November is ready. Log in to the official app to view it.", L),
    ("Main abhi bank mein hun, thori der mein call karta hun", L),
    ("Aaj ka weather bohat acha hai, chalo bahar chalte hain", L),
    ("Hi, this is Ahmed from HR. Your joining date is Monday. Please report at 9 am.", L),
    ("Beta, paise bhej diye hain, jazzcash check kar lena", L),
    ("Warning: fraudsters are sending fake prize messages. Do not click unknown links.", L),
    ("Package delivered to your address. Rate your experience in the Daraz app.", L),
    ("Yaar WiFi ka password bata do, mera phone connect nahi ho raha", L),
    ("Maths ka test kal hai, kisi ke paas notes hain?", L),
    ("Your appointment with Dr. Sara is confirmed for Monday 11 am at Shifa Hospital.", L),
    ("Bhai gaari ka tel khatam ho gaya hai, kahan ho tum?", L),
    ("Class group: kal ka lecture Zoom par hoga, link 9 baje share kar diya jaye ga", L),
    ("Thank you for contacting Telenor. Your complaint number is 88231. We will resolve it within 48 hours.", L),
    ("Mubarak ho, aap ke ghar beta hua hai! Allah usay nek bachay banaye", L),
    ("Order #7712 confirmed. Estimated delivery 3 to 5 working days.", L),
    ("Don't forget to submit the tax return before 30 September.", L),
    ("Aaj raat ki flight hai, 11 baje airport pohanch jana", L),
    ("Aap ka Easypaisa transfer of Rs 3,000 to Ali was successful. Balance Rs 12,430.", L),
    ("Shukriya bhai, tumne bohat madad ki", L),
    ("Dear student, your exam roll number slip is available on the university portal.", L),
    ("Bhai wo link bhej do jo kal tum ne bheja tha, mil nahi raha", L),
    ("Good morning team, standup meeting at 10 am today.", L),
    ("Mere phone ka bill bohat zyada aa gaya hai is mahine, check karna padega", L),
    # ---------------- prize / relief scams ----------------
    ("Mubarak ho! Aap ka number Jazz lucky draw mein 10 lakh ka inaam jeet gaya hai. Claim karne ke liye 0345-1122334 par call karein.", PR),
    ("CONGRATULATIONS! You have been selected to receive Rs 100,000 from BISP Ehsaas program. Register your CNIC here: ehsaas-bisp.top/claim", PR),
    ("Aap ne Honda 125 jeeti hai. Delivery ke liye sirf Rs 5000 tax Easypaisa karein 0300-5566778", PR),
    ("Dear user, you won iPhone 15 Pro in Daraz anniversary lucky draw. Click to claim: daraz-gift.click", PR),
    ("Telenor ki taraf se aap ko Rs 50,000 ka bonus mila hai. Abhi apna CNIC number bhej kar wasool karein.", PR),
    ("WINNER: Your mobile number won 25 lakh in Samsung Pakistan draw. WhatsApp 0312-9988776 to claim your prize.", PR),
    ("Benazir income support program ki nayi qist 25000 jari hui hai. Lene ke liye apni detail yahan daalein: bisp-payment.xyz", PR),
    ("Free Rs 5000 recharge for all Jazz users! Hurry up, offer ends tonight: jazz-free.site/offer", PR),
    ("Aap ka naam PM Laptop scheme mein aa gaya hai, laptop lene ke liye 2000 rupay processing fee jama karwayein.", PR),
    ("Lucky draw result: aap ne 5 lakh jeete hain. Prize lene ke liye pehle 3000 courier charges bhejein.", PR),
    # ---------------- account phishing ----------------
    ("Dear Easypaisa customer, aap ka account suspend kar diya gaya hai. Bahal karne ke liye abhi yahan click karein: easypaisa-verify.top", AP),
    ("HBL Alert: Unusual activity detected on your account. Confirm your identity now at hbl-secure-login.xyz or account will be blocked.", AP),
    ("NADRA: Aap ka CNIC block hone wala hai. Verification ke liye 03001234567 par call karein ya link kholein nadra-verify.click", AP),
    ("Your SIM will be deactivated in 24 hours. Complete biometric verification: pta-sim-verify.info", AP),
    ("Meezan Bank: your card has been suspended. Update your details immediately: meezan-update.online", AP),
    ("Aap ke JazzCash account se 45,000 nikalne ki koshish hui hai. Cancel karne ke liye abhi login karein: jazzcash-secure.xyz", AP),
    ("FBR Notice: Tax refund of Rs 78,500 is approved. Submit bank details at fbr-refund.top to receive.", AP),
    ("UBL Digital: Your password expires today. Reset now: ubl-reset.click", AP),
    ("Daraz: Your account has been locked due to suspicious login. Verify at daraz-secure.site", AP),
    ("Aap ka bijli ka connection aaj raat kat jaye ga, bill fori ada karein is link par: wapda-pay.top", AP),
    # ---------------- OTP / PIN fraud ----------------
    ("Main Easypaisa head office se bol raha hun. Aap ke number par ek 6 digit code aya hai, wo mujhe bata dein warna account band ho jaye ga.", OT),
    ("Sir ghalti se aap ke account mein 20,000 aa gaye hain, mujhe wapas bhej dein aur jo code aya hai wo bhi bata dein.", OT),
    ("Bank se bol raha hun, aap ka ATM card block ho gaya hai. Card number aur pin bata dein taake unblock kar sakun.", OT),
    ("Please send me the OTP you just received, I need it to cancel the wrong transaction.", OT),
    ("Bhai mera Whatsapp number band ho gaya hai, tumhare paas code aya hoga, wo forward kar do jaldi.", OT),
    ("JazzCash support: apna 4 digit pin bata dein taake aap ka masla hal ho sake.", OT),
    ("Madam aap ki lottery nikli hai, claim ke liye apna CNIC aur OTP abhi bhej dein.", OT),
    ("Your account will be closed. To stop this, reply with the verification code sent to your phone.", OT),
    ("Aap ke account mein refund aana hai, bas card ke peeche wala 3 digit CVV bata dein.", OT),
    ("Yeh Meezan bank ki taraf se hai, apna internet banking password aur OTP bataiye security check ke liye.", OT),
    # ---------------- job scams ----------------
    ("Ghar baithe online kaam karein, roz 3000 se 5000 kamayein. Abhi WhatsApp karein 0301-2233445. Registration fee Rs 1000.", JB),
    ("Urgent hiring! Data entry operators needed. Salary 60,000. No experience required. Pay Rs 2500 security deposit to confirm.", JB),
    ("Daraz part time job: like and share products, earn Rs 500 per task. Join Telegram group now: t.me/darazjobs123", JB),
    ("Dubai mein jobs available hain, visa free, salary 1500 dirham. Medical aur processing ke liye Rs 40,000 advance dein.", JB),
    ("Work from home typing job. Weekly payment guaranteed. Starter kit fee Rs 1500. Contact 0333-4455667.", JB),
    ("Amazon product review job: earn 20,000 weekly. Pehle account activate karne ke liye 2000 bhejein.", JB),
    ("Online earning app se ghar baithe lakhon kamayein. Friends ko invite karein aur commission paayein. Deposit 1000 se shuru karein.", JB),
    ("Hiring Facebook ad clickers, 100 clicks = Rs 1000. Join now, joining fee 500 only.", JB),
    ("Saudi Arabia driver job, salary 2000 riyal. Agent fee 30,000 abhi bhejein, visa 15 din mein.", JB),
    ("Part time earning opportunity: 2 ghante kaam, 1500 rozana. Pehle registration karwayein 800 rupay.", JB),
    # ---------------- investment scams ----------------
    ("Apni rakam sirf 10 din mein double karein! 100% guaranteed profit. Abhi invest karein 0300-9988112.", IV),
    ("Crypto trading signals: daily 20% profit guaranteed. Join VIP group: t.me/cryptovip99. Minimum deposit Rs 10,000.", IV),
    ("Forex expert se seekhein aur ghar baithe lakhon kamayein. Risk bilkul nahi. WhatsApp karein.", IV),
    ("Our AI bot makes 5% profit every day. Invest 50,000 and withdraw 150,000 in one month. No risk.", IV),
    ("Plot scheme: sirf 1 lakh dein aur 2 mahine mein 3 lakh wapas lein. Pakki guarantee, kaagzat dikhaye jayenge.", IV),
    ("Bitcoin mining plan: 20,000 invest karein aur hafte ka 8,000 pakka munafa hasil karein.", IV),
    ("Yeh business hai! 25,000 lagayein aur har mahine 10,000 ghar baithe paayein, lifetime.", IV),
    ("Elon Musk giveaway: send 0.1 BTC to this wallet and get 0.5 BTC back instantly.", IV),
    ("Share market ka sure shot tip: kal yeh stock 5 guna ho jaye ga. Abhi paise lagayein.", IV),
    ("Gold investment scheme: har mahine 30% munafa, withdrawal anytime. Join karein 0312-1122110.", IV),
]

FINAL: list[tuple[str, str]] = [
    # ---------------- legitimate ----------------
    ("Bhai aaj raat ki dawat mein kitne log aa rahe hain? khane ka intezam karna hai", L),
    ("Dear customer, your Foodpanda order from KFC is on the way. Estimated arrival 25 minutes.", L),
    ("Meri chabi tumhare paas reh gayi hai, kal subah le kar aa jana please", L),
    ("Your Careem ride receipt: Rs 640. Thank you for riding with us.", L),
    ("Sir mera assignment kal tak extend ho sakta hai? tabiyat theek nahi thi", L),
    ("HBL: Rs 12,000 withdrawn from ATM at Gulshan branch on 14-Dec. Balance Rs 31,540.", L),
    ("Use code 481726 to verify your Foodpanda account. Don't share this with anyone.", L),
    ("Congrats bhai, naye ghar ki bohat bohat mubarak ho!", L),
    ("Tomorrow's lecture is cancelled due to the strike. Stay safe.", L),
    ("Aapi ne kaha hai ke kal shaam ko aap sab chai par aa jayen", L),
    ("PTCL: Your broadband bill of Rs 3,200 is due on 22 Dec. Pay via My PTCL app.", L),
    ("Hi, I am running 10 minutes late, please start without me", L),
    ("Beta exam mein achay marks laye ho, Allah tumhein kamyabi de", L),
    ("Your Daraz refund of Rs 1,450 has been processed and will reflect in your account in 3 to 5 days.", L),
    ("Reminder: Your driving licence renewal appointment is on Monday at 10 am. Carry your CNIC.", L),
    ("Jazz: You have consumed 90% of your data. Subscribe to a new bundle from the Jazz World app.", L),
    ("Yaar mujhe laptop ka charger chahiye, tumhare paas extra hai?", L),
    ("Dear user, your Netflix payment of Rs 1,100 was successful. Enjoy watching.", L),
    ("Please do not share your card details with anyone, even bank staff. Stay safe from fraud. - UBL", L),
    ("Bhai kal ka match dekha? Babar ne kamaal kar diya", L),
    ("Tumhara paper kaisa hua? Mujhe call karna jab free ho", L),
    ("Dear parent, the parent-teacher meeting is on Saturday at 11 am in the school hall.", L),
    ("Meezan Bank: Your monthly profit of Rs 4,310 has been credited to your account ending 2290.", L),
    ("Package ready for pickup at TCS office Gulberg. Bring your CNIC copy.", L),
    ("Mere paas wo file nahi hai, tum dobara email kar do please", L),
    ("Aapko Eid ki dili mubarakbad, Allah ham sab ko khushiyan de", L),
    ("Hamari flight 2 ghante late hai, tum ghar par rukna, hum pohanch kar call karte hain", L),
    ("Sorry bhai, aaj nahi aa sakta, ammi ko doctor ke paas le jana hai", L),
    ("Your Zong 4G bundle is activated. Valid till 31 Dec.", L),
    ("Aap ka bill jama ho gaya hai, shukriya. Receipt number 77231.", L),
    ("Can you please send me your account number so I can transfer the rent?", L),
    ("Tumhara result aa gaya, pass ho gaye ho! Bohat mubarak", L),
    ("Nani ki tabiyat kharab hai, abbu keh rahe hain ke jaldi ghar aa jao", L),
    ("Hello, this is Hamza from the bank's branch. Your cheque book is ready, you can collect it during working hours.", L),
    ("The invoice for October is attached. Kindly arrange the payment by 25th.", L),
    ("Bhai paise kab tak wapas karoge? mujhe zaroorat hai", L),
    ("Aaj jumma hai, masjid chalna hai? main 12:30 par nikal raha hun", L),
    ("Your OTP is 902331 for transaction of Rs 4,500 at Daraz. Do not share with anyone. If not you, call the helpline.", L),
    ("School ki fees ka voucher bhej diya hai, bank mein jama kara dena", L),
    ("Dear customer, your SIM replacement request has been received. Please visit the franchise with your original CNIC.", L),
    ("Let's meet at 6 for the cricket practice, bring your kit", L),
    ("Meri behen ki shaadi ka card bhej raha hun, zaroor aana", L),
    ("Tomorrow is the last date to submit the scholarship form on the official HEC portal.", L),
    ("Salaam sir, aap ka bheja hua report mil gaya, shukriya", L),
    ("Bhai kal tum ne jo gana bheja tha wo kamaal ka tha, aur bhejo", L),
    # ---------------- prize / relief scams ----------------
    ("Dear customer, aap ka SIM number Rs 2,500,000 ke Pakistan Mobile Draw mein select hua hai. Claim karne ke liye 0302-3344556 par rabta karein.", PR),
    ("Ehsaas Kafaalat: aap ke naam 12,000 ki imdad aayi hai. Wasooli ke liye apni CNIC aur mobile number is link par likhein: kafaalat-pk.top", PR),
    ("You have won a free trip to Umrah from Zong lucky draw! Send Rs 4,000 booking amount to confirm your seat.", PR),
    ("Mubarak ho! Careem ki taraf se aap ko Suzuki Alto mili hai. Gaari lene ke liye pehle documentation fee Rs 15,000 jama karwayein.", PR),
    ("Daraz Mega Lucky Winner: Click here to collect your Samsung TV: daraz-winner.xyz/tv", PR),
    ("Aap ka mobile number PTCL ke inaami scheme mein 15 lakh jeet gaya hai. Inaam ke liye apni bank details WhatsApp karein.", PR),
    ("GOVT OF PAKISTAN: Youth loan scheme 50,000 approved for you. Pay Rs 1,000 verification fee at easypaisa 03451239876 to receive.", PR),
    ("Aap ko mubarak ho, Telenor Super Draw mein aap ka number nikla hai! 10,00,000 ka inaam lene ke liye 03401230099 par call karein.", PR),
    ("Free Netflix for 1 year for all Pakistanis! Claim now: free-netflix-pk.click", PR),
    ("Congratulations, you are the 1000th visitor! Claim Rs 20,000 gift card, pay Rs 500 shipping to receive.", PR),
    # ---------------- account phishing ----------------
    ("JazzCash: aap ka mobile account kuch ghanton mein band kar diya jaye ga. KYC mukammal karne ke liye yahan click karein jazzcash-kyc.top", AP),
    ("ALERT: Your Alfalah Bank account has been temporarily restricted. Re-activate at alfalah-reactivate.info", AP),
    ("NADRA: Your CNIC data needs verification within 24 hours or it will be blocked. Update now: nadra-update.top", AP),
    ("Dear customer, your SIM is being blocked as per PTA orders. Verify with fingerprint at pta-biometric.xyz", AP),
    ("Habib Bank: Aap ke account mein ghair mamooli lein dein hui hai. Apni security detail update karein hbl-alert.click", AP),
    ("Netflix: Your payment failed and your account will be cancelled. Update card details: netflix-billing.top", AP),
    ("Aap ka Easypaisa wallet lock ho gaya hai. Unlock karne ke liye apna login aur PIN yahan daalein: easypaisa-unlock.xyz", AP),
    ("Your parcel could not be delivered due to incomplete address. Update details and pay Rs 150 redelivery fee: tcs-redelivery.site", AP),
    ("FBR: Aap ka income tax refund 45,000 tayyar hai. Bank account number is link par daalein fbr-refund.click", AP),
    ("Dear user your Google account will be deleted. Verify your password now: google-verify-account.top", AP),
    # ---------------- OTP / PIN fraud ----------------
    ("Assalam o alaikum, main Meezan bank ke fraud department se bol raha hun. Aap ke account se shak wali transaction hui hai, cancel karne ke liye aap ke number par jo OTP aya hai wo bataiye.", OT),
    ("Bhai urgent hai, mera number block ho gaya hai. Tumhare number par code aya hai, wo mujhe bhej do. Baad mein bata dunga", OT),
    ("Dear customer, to receive your cashback of Rs 5,000 please share the OTP sent to your number.", OT),
    ("HBL officer: sir aap ka card expire ho raha hai, naya card bhejne ke liye 16 digit card number aur expiry date bata dein.", OT),
    ("Easypaisa support: aap ka account verify karna hai, apna 4 digit pin abhi bata dein.", OT),
    ("Sir aap ke account mein ghalti se 50,000 transfer ho gaye hain. Please wapas bhej dein, aur confirmation ke liye OTP bata dein.", OT),
    ("Kindly provide your CVV and card expiry so we can reverse the unauthorized transaction immediately.", OT),
    ("Tumhari Whatsapp verification ka 6 digit code mujhe bhej do, galti se tumhara number daal diya tha", OT),
    ("Telenor customer care: apni SIM ki verification ke liye CNIC number aur OTP bhejein warna SIM band.", OT),
    ("This is the bank. We detected fraud. To secure your account, tell us the code you will receive in the next message.", OT),
    # ---------------- job scams ----------------
    ("Online kaam karein ghar baithe, roz 2000 se 4000 tak kamayein. Sirf Rs 1,500 registration fee dein aur kaam shuru karein. WhatsApp: 0345-6677889", JB),
    ("Hiring: Facebook page managers. Salary 80,000. Interview ke baghair selection. Security deposit Rs 3,000 jama karwayein.", JB),
    ("Canada work visa guaranteed! Salary 4,000 CAD. Advance Rs 100,000 abhi dein, 30 din mein visa.", JB),
    ("Easy online job: just like YouTube videos and get Rs 300 per video. Join our Telegram group: t.me/likejob2024", JB),
    ("Amazon se ghar baithe lakhon kamayein. Training fee 5,000, kaam kal se shuru.", JB),
    ("Apply for Qatar jobs. No experience needed, free accommodation. Medical aur agent fee Rs 25,000 transfer karein.", JB),
    ("Work from home: typing aur data entry. Payment har hafte pakki. Starter pack ki fee Rs 2,000 pehle ada karein.", JB),
    ("Part time job offer: simple task, daily income Rs 5,000. To activate your account send Rs 1,000 to Jazzcash 0300-1122334.", JB),
    ("Pakistan Army civilian jobs 500 seats open. Apply via WhatsApp and pay Rs 6,000 form fee to 03211239988.", JB),
    ("Aap ka CV select ho gaya hai! Joining ke liye Rs 4,500 uniform charges pehle jama karwayein.", JB),
    # ---------------- investment scams ----------------
    ("Sirf 5 din mein paise double! Bitcoin ka naya plan, guaranteed returns. Minimum investment 10,000. Rabta karein 0300-1239876.", IV),
    ("Join our forex group, 100% profit signals daily. Members earned 3 lakh this month. Deposit Rs 20,000 to start.", IV),
    ("Gold ki investment karein aur har hafte 10% munafa paayein, rakam kabhi doob nahi sakti. Call 0321-7788990.", IV),
    ("Earn passive income: put Rs 50,000 in our AI trading platform and get Rs 5,000 daily with no risk.", IV),
    ("Property file par invest karein, 3 mahine mein paisa teen guna. Limited plots, jaldi karein.", IV),
    ("Dogecoin 10x hone wala hai! Aaj hi invest karein, kal bohat der ho jaye gi.", IV),
    ("Network marketing business: ek member banayein aur 5,000 commission paayein, apni team banayein aur crorepati bano.", IV),
    ("Binary trading robot guaranteed win every day. Invest now: robot-profit.top", IV),
    ("Committee ki jagah hamari scheme join karein: 1 lakh dein, 6 mahine baad 2 lakh wapas, rakam ki guarantee.", IV),
    ("Exclusive offer: Invest 25,000 in cattle farming and get Rs 40,000 in 2 months guaranteed.", IV),
]  # written AFTER tuning on DEV and scored only once


FINAL2: list[tuple[str, str]] = [
    # A third set, written after the fixes made for FINAL. This is the independent estimate.
    # ---------------- legitimate ----------------
    ("Bhai tumhari bike ki chabi mere paas hai, shaam ko de dunga", L),
    ("Your Uber trip with Ali has ended. Fare: Rs 520. Rate your driver.", L),
    ("Doctor sahab ne kaha hai ke 3 din ka aaram karna hai, dawai waqt par lena", L),
    ("UBL: Your cheque no. 004512 has been cleared. Thank you for banking with us.", L),
    ("Congratulations! Aap ki team ne regional cricket tournament jeet liya", L),
    ("Aaj shaam 5 baje library mein milte hain, group study karni hai", L),
    ("Your Foodpanda voucher Rs 200 has been added to your account. Valid for 7 days.", L),
    ("Hi Sara, can you review the slides before tomorrow's presentation?", L),
    ("Beta khana kha liya? jaldi ghar aa jana, bahar andhera ho gaya hai", L),
    ("Dear customer, your Ufone package expires today. Please recharge to continue enjoying our services.", L),
    ("Mujhe pata nahi tha ke tum bimar ho, jaldi theek ho jao, Allah shifa de", L),
    ("Your Amazon order has shipped. Expected delivery Thursday.", L),
    ("Thanks for your payment of Rs 8,000. Your receipt is attached.", L),
    ("Bhai transport ka kharcha bhej do, 3500 bana hai", L),
    ("Your Meezan Bank internet banking password was changed successfully. If this was not you, call the helpline.", L),
    ("Aap ke account mein Rs 25,000 transfer ho gaye hain. Shukriya.", L),
    ("Admission test ka result 20 Dec ko university website par aa jaye ga", L),
    ("Salam, kya aap kal 11 baje mere office aa sakte hain? Kuch documents sign karwane hain", L),
    ("Reminder: Your car insurance renews on 5 January. Contact your agent for details.", L),
    ("Mubarak ho, aap ki beti ka rishta pakka ho gaya hai!", L),
    ("Hello, your online shopping parcel is at the gate, please collect it", L),
    ("Your electricity meter reading for this month is 412 units. Bill will be issued shortly.", L),
    ("Yaar mera phone charge nahi ho raha, tumhara charger de do ek din ke liye", L),
    ("OTP 773921 is valid for 3 minutes. Never share it with anyone including bank employees.", L),
    ("Bhai wo wali movie bohat achi thi, tum bhi dekho", L),
    ("Dear student, hostel fee challan has been generated, kindly pay at any HBL branch before 10 Jan.", L),
    ("Aaj office se jaldi chhutti mil gayi, chalo shopping chalte hain", L),
    ("Aap ki darkhwast manzoor ho gayi hai, kal se kaam par aa jayen", L),
    ("Final reminder: Your Careem Pay wallet balance is Rs 1,200.", L),
    ("Papa ne kaha hai ke gaari service ke liye de do, kal wapas mil jaye gi", L),
    # ---------------- scams ----------------
    ("Pakistan Post lucky draw: aap ke naam 8 lakh ka inaam nikla hai. Apna address aur CNIC bhejein taake cheque bheja ja sake.", PR),
    ("Dear user, you have won a brand new Honda Civic! To claim, reply with your full name and pay Rs 10,000 registration.", PR),
    ("Mubarak! Jazz 4G lucky customer ke liye Rs 75,000 ka cash prize. Wasool karne ke liye 03056677889 par SMS karein.", PR),
    ("Your number has been selected for the PM Digital Youth Grant of Rs 120,000. Apply here: youth-grant-pk.top", PR),
    ("Lucky Draw Winner! Easypaisa ne aap ko Rs 200,000 jeeta hai. Tax ada karne ke liye pehle Rs 7,000 bhejein.", PR),
    ("Aap ne Flip Phone jeeta hai. Delivery charges Rs 3,500 Easypaisa 03451112222 par bhejein.", PR),
    ("Congratulations! Your Binance account has won 2 BTC. Click to withdraw: binance-claim.xyz", PR),
    ("Dear MCB customer, your internet banking is blocked. Unblock it now: mcb-unblock.online", AP),
    ("Aap ke Daraz account par tashweesh nak sargarmi hui hai, abhi tasdeeq karein daraz-confirm.top", AP),
    ("Your Ufone SIM will be permanently blocked tomorrow. To avoid, verify your CNIC at ufone-cnic-verify.click", AP),
    ("Bank Alfalah: login attempt from new device. If it was not you, secure your account here: alfalah-secure.xyz", AP),
    ("Aap ka Sui Gas ka connection kata ja raha hai. Bill ke liye yahan click karein: sngpl-bill.top", AP),
    ("ALERT! Apni NADRA family registration certificate ke liye foran rabta karein 03112233445 warna aap ka record block ho jaye ga", AP),
    ("Hello, I am calling from NayaPay. We need to verify your identity, please tell me the code you received by SMS.", OT),
    ("Aap ke account ki security ke liye apna ATM pin mujhe bata dein, main bank ka manager hun.", OT),
    ("Sir main Allied Bank se hun, aap ka card block hone se bachane ke liye OTP abhi bata dein.", OT),
    ("Bhai mere account mein masla hai, tumhare number par OTP aaye ga wo mujhe bata dena jaldi", OT),
    ("To confirm your prize delivery, please send the 6 digit code that we just texted you.", OT),
    ("Dear customer, to avoid account suspension, reply with your CNIC and the OTP sent to you.", OT),
    ("Online typing job: daily Rs 3,000. Join karne ke liye Rs 2,000 deposit karein, refundable.", JB),
    ("Gulf jobs for freshers! Salary 120,000 PKR. Pay Rs 50,000 for visa processing, job guaranteed.", JB),
    ("Earn money by watching ads on your phone, Rs 1,000 daily. Account activation fee Rs 1,500.", JB),
    ("Bahar ke mulk mein naukri chahiye? Humari company aap ko 30 din mein bhej deti hai, pehle 20,000 advance.", JB),
    ("Telegram task job: complete simple tasks and earn Rs 5,000 per day. Pay Rs 3,000 membership fee to start.", JB),
    ("Sirf Rs 5,000 lagayein aur har din 1,000 kamayein, 100% pakka, pesa kabhi nahi doobta.", IV),
    ("Join our crypto mining pool, 15% daily return guaranteed. Deposit now and withdraw anytime.", IV),
    ("Aap ke 1 lakh 45 din mein 3 lakh ho sakte hain. Humari trading team ki guarantee hai. Rabta karein 03341122334", IV),
    ("Land investment: Rs 200,000 invest karein aur 6 mahine mein Rs 600,000 pakka wapas payein.", IV),
    ("Special forex offer: our experts double your money in 2 weeks. No risk, full refund guarantee.", IV),
    ("Zero risk business: invest Rs 30,000, earn Rs 90,000 in 20 days. Limited slots, hurry.", IV),
]


FINAL3: list[tuple[str, str]] = [
    # Written after every fix and setting was frozen. Scored once: this is the untuned estimate.
    ("Bhai mujhe kal subah airport chhor doge? flight 7 baje ki hai", L),
    ("Your NayaPay payment of Rs 1,800 to Foodpanda was successful.", L),
    ("Beta, school ki fees jama karwa di hai, receipt tumhare bag mein hai", L),
    ("Dear customer, your Zong SIM has been successfully activated. Welcome to Zong.", L),
    ("Kal raat ki party ka maza aa gaya, sab ne bohat enjoy kiya", L),
    ("Hi, I have attached the quotation. Please confirm if the prices are acceptable.", L),
    ("MCB: Your ATM card ending 7781 has been dispatched to your registered address.", L),
    ("Aap ka order Daraz se nikal chuka hai, 2 din mein pohanch jaye ga", L),
    ("Mama, aaj mera result aa gaya, main first aaya hun!", L),
    ("Please confirm if you can attend the family dinner on Sunday at 8 pm.", L),
    ("Verification code: 845120. This code will expire in 10 minutes.", L),
    ("Bhai, mujhe apna CNIC ki copy WhatsApp kar do, form bharna hai", L),
    ("Dear customer, your gas bill for November is Rs 2,430. Due date 25 Dec.", L),
    ("Sir, I will submit the assignment by tonight, sorry for the delay", L),
    ("Aaj ki cricket match ka score kya hai?", L),
    ("Your electricity complaint 55120 has been resolved. Thank you for your patience.", L),
    ("Meezan Bank: A sum of Rs 9,000 has been transferred from your account to Ahmed Khan.", L),
    ("Ammi ko hospital le ja raha hun, dua karna", L),
    ("Reminder: Your annual bike registration is due next month. Visit the excise office.", L),
    ("Congratulations on your marriage! May Allah bless you both.", L),
    ("SMS winner! Aap ka number Zong ke Mega Jackpot mein 20 lakh jeet gaya, prize lene ke liye pehle Rs 5,000 processing fee bhejein.", PR),
    ("BISP: Aap ka Ehsaas Rashan Riayat 10,000 approve hua hai. Apna CNIC aur account number yahan daalein ehsaas-rashan.xyz", PR),
    ("You have been chosen to receive a free laptop from the government. Pay Rs 2,500 delivery charges to receive.", PR),
    ("Aap ko mubarak ho! Aap ki Easypaisa app ne aap ko Rs 50,000 ka bonus diya hai. Claim karne ke liye link par click karein: ep-bonus.top", PR),
    ("Dear Meezan customer, your debit card has been blocked. Reactivate within 2 hours: meezan-card-unlock.top", AP),
    ("Aap ki SIM 12 ghanton mein block ho jaye gi. Fori biometric tasdeeq karein: sim-biometric-pk.click", AP),
    ("Urgent: Your PayPal account has been limited. Confirm your details at paypal-secure-verify.xyz", AP),
    ("TCS: Your parcel is on hold. Pay Rs 200 customs fee to receive it: tcs-parcel-pay.site", AP),
    ("Aap ke account mein shak wali activity hai. Apna username aur password abhi yahan bhejein warna account band.", AP),
    ("Madam, main JazzCash se bol raha hun, aap ke account mein 15,000 aaye hain ghalti se, jo 4 digit code aaye wo bata dein.", OT),
    ("Brother I accidentally sent you a code on SMS, please read it to me, it's urgent.", OT),
    ("Aap ka bank account freeze hone wala hai. Bachne ke liye apna debit card ka pin aur OTP abhi bhejein.", OT),
    ("Sir please share your Easypaisa PIN so we can complete your cashback", OT),
    ("Ghar baithe Amazon par kaam karein, mahine ke 1 lakh. Registration ke liye Rs 3,000 jama karwayein.", JB),
    ("Dubai ki company mein driver chahiye, salary 2,500 dirham. Visa fee 45,000 pehle dein.", JB),
    ("WFH job: Telegram par links share karein aur 2,000 daily kamayein. Pehle 1,000 ki membership lein.", JB),
    ("100% pakka munafa: Rs 10,000 lagayein aur 15 din mein Rs 25,000 wapas lein. Abhi join karein 03001239988.", IV),
    ("Our crypto bot guarantees 30% monthly profit. Minimum deposit Rs 15,000. Join: t.me/botprofit77", IV),
    ("Business partnership: Rs 1 lakh lagayein, har mahine Rs 20,000 fixed profit, lifetime. Koi risk nahi.", IV),
    ("Is stock mein invest karein, kal tak paisa double ho jaye ga, insider information hai.", IV),
]


def evaluate(engine, rows: list[tuple[str, str]]) -> dict:
    """Score the full system. 'flagged' means the verdict is not 'safe'."""
    legit_ok = legit_n = caught = scam_n = dangerous = cat_ok = 0
    errors = []
    for text, label in rows:
        r = engine.analyze(text, explain=False)
        flagged = r["verdict"] != "safe"
        if label == "legit":
            legit_n += 1
            legit_ok += not flagged
            if flagged:
                errors.append(("FALSE ALARM", label, r["verdict"], r["category"], round(r["risk"], 2), text))
        else:
            scam_n += 1
            caught += flagged
            dangerous += r["verdict"] == "dangerous"
            cat_ok += flagged and r["category"] == label
            if not flagged:
                errors.append(("MISSED SCAM", label, r["verdict"], r["category"], round(r["risk"], 2), text))
            elif r["category"] != label:
                errors.append(("WRONG TYPE", label, r["verdict"], r["category"], round(r["risk"], 2), text))
    n = len(rows)
    return {
        "messages": n, "legit": legit_n, "scams": scam_n,
        "normal_stays_normal": round(legit_ok / max(1, legit_n), 4),
        "scams_flagged": round(caught / max(1, scam_n), 4),
        "scams_dangerous": round(dangerous / max(1, scam_n), 4),
        "scam_type_correct": round(cat_ok / max(1, scam_n), 4),
        "overall_correct": round((legit_ok + caught) / max(1, n), 4),
        "errors": errors,
    }


def report(res: dict, title: str) -> str:
    out = [f"{title}: {res['messages']} messages ({res['legit']} normal, {res['scams']} scams)",
           f"  normal messages kept normal : {res['normal_stays_normal'] * 100:5.1f}%",
           f"  scams flagged               : {res['scams_flagged'] * 100:5.1f}%",
           f"  scams rated 'dangerous'     : {res['scams_dangerous'] * 100:5.1f}%",
           f"  scam type identified        : {res['scam_type_correct'] * 100:5.1f}%",
           f"  overall correct (safe/flag) : {res['overall_correct'] * 100:5.1f}%"]
    for kind, label, verdict, cat, risk, text in res["errors"]:
        out.append(f"  {kind:11s} true={label:16s} got={verdict}/{cat} risk={risk}  {text[:90]}")
    return "\n".join(out)
