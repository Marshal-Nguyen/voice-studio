# Testing the App Store version

Go through this with the build that will be submitted, on a user account of the Mac that never had Mimvox. Write the
date, the Mac, macOS and the build number beside each run.

## The first time

- [ ] The first screen opens, names the sizes, and downloads nothing before the button is pressed
- [ ] A download stops, goes on after a restart of the app, and ends with the engine ready
- [ ] No internet during a download: a clear message, and it goes on later
- [ ] A module is removed and the disk space comes back

## Everything the app does

- [ ] Voice: the microphone question appears, a part is recorded; a voice is made from a file
- [ ] Speak: one sentence each with OmniVoice, HolosTTS, ZONOS3-Mini, VoxCPM2, Chatterbox and dots.tts
- [ ] Book: two chapters, pause, quit, go on
- [ ] Design: a voice, kept and used
- [ ] Translate and dub a video with music; subtitles in the picture; replace photos
- [ ] Convert voice, with a trained and an untrained voice
- [ ] Train: to the end, and once again with the app quit in the middle
- [ ] Every export format, a file dropped on the window, a file saved outside Documents
- [ ] The local API on and off
- [ ] Check a file: a file from each mode
- [ ] A voice file from the normal version, and one back into it

## The purchase

- [ ] Commercial, Buy, the rules, Commercial on; the number appears and the engine starts again with it
- [ ] Cancel in Apple's sheet: nothing changes
- [ ] Quit, internet off, start: Commercial is on
- [ ] The app deleted and installed again: Restore purchases
- [ ] A refund (App Store Connect, sandbox account): back to Personal when no work runs
- [ ] Save licence file, open it in the normal version on another computer
- [ ] Sign in with a licence from the website; a wrong code; sign out

## At the end

- [ ] After Quit, and after Force Quit during training, no process of Mimvox is left
- [ ] A whole session watched with a network monitor: only the hosts in the privacy policy
- [ ] Speed against the normal version on the same Mac: start, one sentence per model, one minute of training
- [ ] A Mac with 8 GB: the memory warning comes before the Mac gets stuck

## Runs

| Date | Mac, macOS | Build | Result |
| --- | --- | --- | --- |
