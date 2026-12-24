# Mimvox commercial licence

Valid from 19 December 2026

## In short

- Mimvox is free for personal, non-commercial use. This licence adds the right to use it for paid work: to sell
  audiobooks, earn money with videos, or work for clients.
- It covers what you make in **Commercial mode**. What you made in Personal mode stays non-commercial.
- Commercial mode needs a voice model that may be used commercially. OmniVoice may not. If it is the only one you have,
  you have to install another one first, which is free. Voices designed with OmniVoice and exact Ukrainian word stress
  are left out too (section 4).
- It costs $29 + the VAT or sales tax of your country once (799 Kč including VAT in Czechia) and has no end date. It is
  for one person, on one computer at a time, and you can move it as often as you like.
- The speech you make in Commercial mode carries your licence number.
- You answer for the rights to the text and for the consent of every person whose voice you clone.

This summary helps you find your way. The sections below are what counts.

## 1. Words used here

- **Mimvox** is the desktop app and the programs that come with it, as published at
  <https://github.com/tarpetos/mimvox>.
- **We** and **us** are the seller: Taras Hevlich (tarpetos), a sole trader registered in the Czech Trade Licensing
  Register, IČO 30209382, Rostislavova 1362/24, Nusle, 140 00 Praha 4, Czech Republic, <mimvox@hevlich.com>.
- **You** are the buyer. If the buyer is a company or pays for someone else, the rights and duties of the contract are
  the buyer's, and the person named in the licence file is the one person who may use Mimvox under it.
- The **licence file** is the signed file you get by email after you pay. It holds your name, your **licence number**
  (such as MVX-0427193) and the date.
- **Personal mode** and **Commercial mode** are the two positions of the switch at the top of the Mimvox window.
  `mimvox-server`, the program without a window, has the same two modes and changes them with a command. The mode at the
  time a file is made decides what that file may be used for.
- **Your work** is what you make with Mimvox in Commercial mode, such as speech, subtitles and translations, and
  everything you make from it. A voice itself, meaning a voice file that others can speak with, is not part of it
  (section 4).
- **Third-party models** are the voice models and other parts by other authors that Mimvox downloads to your computer or
  that come with it. They are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## 2. What you may do

1. You may use Mimvox in Commercial mode for commercial purposes. Examples: audiobooks you sell, videos that earn money,
   advertising, courses, games, and work for clients.
2. You may publish, sell and license your work, or hand it to a client. Your clients and listeners need no licence of
   their own for it. We ask for no share of what you earn and set no limit on how much you make.
3. We claim no rights in your work. Whether the law gives you copyright in generated speech differs by country, and this
   licence cannot change that.
4. The licence has no end date. Section 10 says when it can end.
5. It comes on top of the free [PolyForm Noncommercial License](LICENSE.md). You keep every right that licence gives
   you, and Personal mode works as before. You may also try Mimvox in Personal mode to decide whether to buy, even if
   you plan commercial use and the free licence would not allow that. What you make while trying stays non-commercial.
6. It is not limited to the version you bought it with: later versions of Mimvox are included. We do not promise that
   new versions will come, or that a model or a feature stays in them. If you are a consumer, this does not take away
   your right to have faults put right (section 11).

## 3. One person, one computer at a time

1. The licence is for one person, who must be an adult. Someone who works with you and uses Mimvox commercially needs a
   licence of their own. A company buys one licence for each person who uses Mimvox and types that person's name at
   checkout.
2. It is active on one computer at a time. To move it, load the licence file on the other computer, or press "Use on
   this computer" if the file is already there. The computer it was active on before learns this the next time it asks
   the licence server (section 8). The app then goes back to Personal mode, and `mimvox-server` does not start again in
   Commercial mode. You can move the licence any number of times, and you do not need the old computer for it. After a
   move, do not make paid work on the old computer, even if it still shows Commercial mode.
3. Each user account and each separate container counts as a computer of its own. A copy of a virtual machine, a
   container volume or a settings folder is another computer too, even if the licence server cannot tell them apart. A
   container that you make again with the same data folder stays the same computer. So two user accounts on one PC
   need two moves, or two licences.
4. If you want to use Mimvox commercially on two computers at once, you may buy two licences.
5. You may keep copies of the licence file for yourself. Do not give it to others or publish it. You may not sell the
   licence or give it away, unless the law gives you that right.
6. Personal mode needs no licence, on any number of computers.

## 4. What the licence does not cover

1. **Anything made in Personal mode**, before or after you bought the licence. Commercial mode does not export it, and a
   book started in Personal mode does not go on there. Where Mimvox does not recognise such a file, it is still not
   covered. Make it again in Commercial mode if you want to use it commercially; for a book, "Make a commercial copy"
   takes the same text as a new book and reads it again from the start. A file that mixes speech from both modes counts
   as made in Personal mode.
   Your voices are different: a voice made from recordings of a real person, or designed with a model that Commercial
   mode allows, can be used in both modes. A voice made from any other speech that Mimvox generated in Personal mode
   cannot. If Mimvox does not know where a voice comes from, for example an older one, it asks you: "Did a model make
   this voice?" Commercial mode refuses the voice until you answer that it is a recording. A wrong answer does not give
   you the right to use the voice commercially. Mimvox cannot recognise every such voice, for example when an older clip
   of it in another language came from generated speech. If Mimvox does not ask, the voice is still not covered.
2. **The parts that Commercial mode greys out**: the OmniVoice voice model, voices designed with it, and exact Ukrainian
   word stress (HolosTTS). OmniVoice's own licence forbids commercial use. The word stress relies on a language model
   trained on data that is licensed for non-commercial use only. Getting round the switch gives you no right to use
   these parts commercially. So you need at least one of the other voice models: ZONOS3-Mini, dots.tts, VoxCPM2 or
   Chatterbox. They are free to download in the app, and they are not part of what you pay for.
3. **Mimvox itself.** You may not sell it or rent it out, and you may not offer Mimvox as a service, for example a
   website or an API where other people make speech with it. Making speech yourself for a client is allowed. Section 3
   says when the licence can pass to someone else.
4. **The name and the logo of Mimvox.** You may say that you made something with Mimvox. You may not suggest that we
   made or approved it.
5. **The source code**, beyond section 2. Changing and sharing it stays under the
   [PolyForm Noncommercial License](LICENSE.md). You may not make paid work with a version of Mimvox
   whose code you or others changed. Building it yourself from our unchanged source is fine.
6. **A voice itself.** You may sell recordings, but you may not sell or hand over a voice file that others can speak
   with, such as an exported or a trained voice.

## 5. Third-party models

1. Third-party models keep their own licences, and you have to follow them. We cannot give you rights that belong to
   their authors. Nothing in this licence limits a right that the licence of a third-party part gives you.
2. Commercial mode leaves out what we know may not be used commercially. For the rest we go by what the authors state.
3. **We do not say that all training data was cleared for commercial use.** We know of two models that were trained
   partly on data that is for non-commercial use only: **Mel-Band RoFormer**, which separates voices from music, and
   **RMVPE**, which finds the pitch when a voice is trained and when a trained voice speaks. Both are published under a
   licence that allows commercial use (MIT). Whether their training data changes that is not a settled question. If you
   do not want to rely on them, leave out background music removal, dubbing that keeps the music, and trained voices.
   The options for music are often ticked already; you can turn the **Music removal** module off in Settings. A voice
   also speaks without training.

## 6. What you answer for

1. **The text.** You need the right to have it read aloud and sold: your own text, one in the public domain, or one
   whose owner allowed it.
2. **The voice.** Clone only your own voice, or the voice of a person who explicitly allowed it. Their permission has to
   cover commercial use. Get it in writing and keep it. A voice and the recordings it was made from are personal data
   of that person, and in paid work you are responsible for them under data protection law. If the person withdraws the
   permission, stop making new recordings with the voice and delete the voice and the recordings it was made from. What
   happens to work you already sold is a matter between you and that person.
3. **Everything else you put in**, such as videos, music and recordings.
4. **The law and the platform rules** where you sell and publish. In the EU, the AI Act (Regulation (EU) 2024/1689,
   article 50) makes you tell your listeners that speech in the voice of a real person was made by AI, at the latest
   when they first hear it. This holds also when that person agreed. In a work that is clearly artistic or fictional,
   such as an audiobook of a novel, a note that does not disturb the work is enough, for example in the description or
   the credits. Other countries and many platforms have rules of their own. The mark and the tag from section 7 do not
   do this for you: a listener cannot hear or see them.
5. **What is forbidden.** You may not use Mimvox
   - to pretend to be a real person, or to make anyone believe that speech came from a person who did not say it;
   - for fraud, or to get around a check that recognises people by their voice;
   - to harass, threaten, defame or exploit anyone, or to make content that sexualises a person or involves a minor;
   - to spread false information, to deceive voters, or for anything that is illegal where you or the listener live;
   - in high-risk settings that the licence of a model forbids, such as medical diagnosis or critical infrastructure.
6. The [disclaimer and terms of use](DISCLAIMER.md) explain more. For what you do in Commercial mode, this licence
   counts where it differs from the disclaimer or from the free licence.

## 7. The licence number in your files

1. The speech you make in Commercial mode carries your licence number in the sound, as a mark made of very small changes
   in loudness, and in the file's tag, where anyone can read it. This cannot be turned off. Raw AAC and PCM from the
   local API have no place for a tag, and pieces under 0.1 seconds have no mark in the sound. Subtitle files carry
   neither. When Mimvox joins speech made under several licences into one file, the tag names all of them. Speech made
   with Chatterbox also carries a watermark of its maker, Resemble AI. It does not hold your licence number.
2. Anyone who has the number can look up on our website whether it is valid and in which month it was issued. The page
   does not show your name. The number is the same in all your files, so it can connect them with each other.
3. **What the mark is for.** It is evidence that a recording was made under your licence, for example when someone else
   uploads it as theirs.
4. **What it is not.** It is not a lock and it stops nobody from copying. It is not a registration of copyright. Its
   pattern is in the public source code of Mimvox, so someone with the skill can remove it or add another number.
   Several marks laid over each other can also give a number that is none of theirs. We do not promise that it can be
   read from every copy. Short pieces and strong changes to the sound can make it unreadable.
5. You may cut, mix, convert and edit your work as you like, even if that weakens the mark. Do not remove the mark or
   the number on purpose, do not put someone else's number into a file, and do not help others do so.
6. "Check a file" in the app's Settings looks for the mark in an audio or video file, in both modes and without the
   internet. Only the mark in the sound counts there: anybody can write or change a tag, so a tag proves nothing. If no
   mark is found, that does not mean that Mimvox was not used. What we measured is in the
   [test of the mark](docs/mark-test.md).

## 8. The licence server and your data

1. Mimvox asks our licence server at two moments: when you switch Commercial mode on, and when Mimvox starts with
   Commercial mode chosen. Loading a licence file and moving it to another computer are part of switching it on. In
   Personal mode it does not ask, unless you load or move a licence. `mimvox-server` asks at the same moments.
2. It sends the licence file (with your name, your number, the date and an internal id), a random id made for the
   computer, the version of the app, and whether you want to move the licence to this computer.
   It sends no texts, no voices and no files. Like every connection on the internet, the request also shows the server
   your internet address. "Is it valid?" in "Check a file" opens our website in your browser, with the licence number in
   the address.
3. The first time on a computer needs the internet. After that Commercial mode also works without it: a server that does
   not answer does not turn it off, but a signed answer that the licence was moved or has ended does. If the licence
   file or the server's confirmation is lost or damaged on your computer, Commercial mode stays off there until the
   server confirms the licence again.
4. We keep your name, email address, order number, licence number, the id of the active computer and the dates that
   belong to them. If the licence ends or is restored, we also keep the date and the reason. We keep the numbers of
   refunded orders. If you send a notice of withdrawal through our page, we keep what you typed there and when. Why we
   keep them, for how long, who handles them for us and what you can ask for is at <https://hevlich.com/privacy>.
5. If we ever shut the licence server down, we will first publish a last version of Mimvox in which your licence works
   without it.

## 9. Price, payment and refunds

1. The price is $29 + the VAT or sales tax of your country. If you buy from Czechia, it is 799 Kč including VAT. You pay
   it once, and you see the full price before you pay.
2. Stripe handles the payment. The order is sold through Link, a service of Stripe, so Link appears on your receipt and
   answers questions about the payment. We stay the seller and stay responsible for refunds. To withdraw or to ask for
   a refund, write to us or use the page in point 4, not to Link.
3. The licence file and these terms come by email after the payment. If the email does not arrive or you lose the
   file, write to <mimvox@hevlich.com>.
4. **14 days to change your mind.** You can withdraw from the purchase within 14 days of the day you paid, without
   giving a reason, and get everything you paid back, with the tax. Any clear message is enough: use "Withdraw from
   contract" at <https://hevlich.com/mimvox/licence/withdraw>, the form at the end of this text, or write to
   <mimvox@hevlich.com>. If you use the page, we confirm by email without delay that we got your notice. It is in time if
   you send it before the 14 days are over. The money goes back the way you paid, within 14 days of your message. In some
   cases Stripe can also pay you back by itself, up to 60 days after the payment.
5. If you buy as a consumer, the law may give you more rights. Nothing here takes them away.

## 10. When the licence ends

1. It ends when everything you paid, with the tax, is paid back to you, because of a refund or because your bank took
   the payment back. A partial refund does not end it.
2. Otherwise it lasts for ever, with one exception. We may end it if you seriously break these terms and we can show it.
   Examples: you cloned someone's voice without their permission, used Mimvox for fraud, gave the licence file to
   others, removed the mark on purpose, or sold access to Mimvox.
3. Before we do that, we write to the email address you bought with, say what is wrong, and give you 32 days to answer
   and to put it right. If you put it right in that time, the licence goes on. If you think we are wrong, you can tell
   us why, and you can go to court.
4. When the licence has ended, the app goes back to Personal mode the next time it asks the server, as soon as no work
   is running. `mimvox-server` does not start again until you choose Personal mode. You can go on using Mimvox for
   non-commercial purposes under the free licence. From the day the licence ends you may not make new paid work, even if
   the app or the server still runs in Commercial mode.
5. **Work you made before.** After a refund, or when your bank took the payment back, copies that you had already sold
   and work that you had already handed to a client may stay in use. Everything else from that time you may no longer use
   commercially, also what you published yourself: you take the audiobook off sale and stop earning money with the video.
   If we end the licence because you broke these terms, you may not go on using the work that broke them commercially;
   the rest may stay in use.

## 11. No warranty

1. As far as the law allows, Mimvox comes as it is, without a warranty.
2. Generated speech can contain mistakes: wrong or missing words, odd stress, noise. Quality differs between languages,
   voices and models. Listen to your work before you sell it. You can try every voice model that Commercial mode allows
   in Personal mode before you buy.
3. If you buy as a consumer, the law gives you rights when digital products are faulty, whatever this section says. You
   can report a fault that shows within two years of the purchase. If it shows within the first year, it counts as there
   from the start unless we show otherwise. We have to put it right in a reasonable time, and we provide the updates
   that are needed to keep Mimvox working as described for as long as you can reasonably expect. If we do not put a
   fault right, you can ask for a lower price or your money back. Write to <mimvox@hevlich.com>. We confirm in writing
   when we got your complaint and how we dealt with it.

## 12. Liability

1. **If you buy as a consumer**, we are liable as the law says. The limits below do not apply to you.
2. **If you buy for your business**, we are not liable for lost profit, lost data, or claims by others about your work,
   and what we owe you in total is limited to the price you paid, as far as the law allows. This does not limit
   liability for harm caused on purpose or by gross negligence, for harm to a person's life, health or other personal
   rights, or any other liability that the law does not let us limit.
3. **If you buy for your business** and someone makes a claim against us because of your texts, because of the voices and
   recordings you used, or because you broke these terms, you pay what the claim costs us, with reasonable legal costs.
   We tell you about the claim without delay and do not accept it without asking you.

## 13. Law and disputes

1. Czech law applies. If you are a consumer, you also keep the protection of the mandatory rules of the country where
   you live, and you can go to court where the law lets you. If you buy for your business, the courts of Prague decide,
   as far as the law allows.
2. If something is wrong, please write to us first: <mimvox@hevlich.com>. If we cannot agree and you are a consumer, you
   can turn to the Czech Trade Inspection Authority (Česká obchodní inspekce),
   <https://www.coi.gov.cz/informace-o-adr/>, for an out-of-court settlement. It is free.

## 14. Changes to these terms

1. The terms that apply to you are the ones published on the day you bought the licence. A later text does not take
   anything away from you. You may choose a newer text if you like it better.
2. Earlier texts stay readable in the history of `COMMERCIAL-LICENSE.md` at <https://github.com/tarpetos/mimvox>.
3. If a part of these terms is not valid, the rest still applies.
4. The English text is the one that counts. There is no other language version of this licence. A short summary in
   another language on our website does not change it.
5. The general terms at <https://hevlich.com/terms> fill the gaps. Where they and this licence differ, this licence
   counts for Mimvox.

## Form for withdrawing from the purchase

(Fill in this form and send it back only if you want to withdraw from the contract.)

> **Notice of withdrawal from the contract**
>
> To: Taras Hevlich, Rostislavova 1362/24, Nusle, 140 00 Praha 4, Czech Republic, mimvox@hevlich.com
>
> I hereby give notice that I withdraw from my contract for the supply of this digital content: Mimvox commercial licence
>
> Ordered on: …
>
> Name of the consumer: …
>
> Address of the consumer: …
>
> Signature of the consumer (only if this form is sent on paper): …
>
> Date: …

Your licence number (MVX-…) helps us to find the purchase, but you do not have to give it.
