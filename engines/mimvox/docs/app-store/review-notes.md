# Notes for App Review

The text between the lines goes into App Review Information, Notes (4,000 characters at most). Fill in `<…>` there, never
here: the test address and its code stay out of the repository.

---

1. Screen recording: attached. Recorded on <Mac model, macOS version>, build <number>. It shows the first start, a model
   download, a voice made from a recording, speech, a book, a dubbed video, Check a file, the purchase, what it unlocks,
   and Restore purchases.

2. Purpose and audience: Mimvox reads texts, books and videos aloud in the user's own voice. It is for people who narrate:
   authors, teachers, video makers, and people who want to keep their voice.

3. How to use it: no account is needed. Fastest way: first start, keep the suggested model or choose a smaller one, press
   Download (a few GB, so please allow some minutes). Voice: record one part or choose an audio file. Speak: type a
   sentence, press Generate. Dubbing, training and the other voice models are optional downloads in Settings, Modules.
   The app needs a Mac with Apple silicon.

4. External services: everything runs on the Mac. Only model data (weights) is downloaded, after the user asks for it, from
   Hugging Face and three other hosts, checked by SHA-256. No code is downloaded: all programs and Python code are in
   the app. Our server hevlich.com is asked only about licences (see below).

5. Regions: the app works the same everywhere.

6. Regulated content or third-party material: does not apply. The models are used under their open licences, listed in
   Settings, Third-party notices.

Consent: the licence terms make the user answer for the consent of every person whose voice they clone, and the form
that imports a trained voice asks them to confirm it. All generated speech carries an inaudible mark, and Settings,
Check a file finds it.

In-app purchase (com.hevlich.mimvox.commercial): press "Commercial" at the top of the window; the dialog shows the price
and the Buy button. All features are free for personal use. The purchase lets people sell what they make. In Commercial
mode OmniVoice and two smaller parts are grey, because their authors do not allow commercial use. So please install
ZONOS3-Mini as well (Settings, Modules) to generate speech in Commercial mode.

The purchase is unlocked by StoreKit alone and works offline. Afterwards our server gives the buyer a licence number. It is
only a label written into the files they make, not a key in this app. A buyer can also save a licence file, to use the
same purchase in the version of Mimvox for other systems.

Licences bought outside the app (guideline 3.1.3(b)): customers who already own the same licence can sign in with their
email address and a code from an email. The same licence is sold in the app as the in-app purchase, and the app's
purchase screen does not name or link to any other way to buy. To try it: Commercial, "I already have a licence", address <test address>,
Send code, code <code>.

Sandbox: the local API (off by default) is why the app has the incoming connections entitlement; it answers on this Mac
only unless the user changes that.

---

# Shot list for the recording

By an owner, on a Mac with the newest macOS, with the processed build from TestFlight, on a user account that never had
Mimvox, and with a purchase history that has no commercial licence. Do Not Disturb on, nothing private on the screen.
Cut the waiting out of downloads.

1. Open Mimvox from the Applications folder. The first screen; choose OmniVoice and ZONOS3-Mini; Download.
2. Voice: allow the microphone, read one part. Then choose an audio file.
3. Speak: one sentence in that voice, then save it as MP3.
4. Book: open a short text and let it read two sentences.
5. Translate & dub: a 20-second video into another language.
6. Convert voice, then Train: start it, show the progress, cancel.
7. Commercial: the dialog with the price, Buy, Apple's sheet, the rules, the switch on Commercial, OmniVoice grey.
8. Generate one sentence with ZONOS3-Mini. Settings, Check a file: the number is found.
9. Settings, Commercial licence: the number, Save licence file. Restore purchases is in the Commercial dialog before the
   purchase: show it once before step 7.
10. Settings, Terms and privacy: open each of the four.
11. "I already have a licence": show the form, without sending.
