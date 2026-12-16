# Splice Sample Explorer

![Sample Explorer: browse, audition and layer a local Splice-style sample library in the browser](docs/preview.png)

This works best when you have your own selected samples downloaded to a folder on your machine. It helps you explore your own chosen loops and put them together to give you ideas for your next masterpiece.

It is a single HTML file for a local sample library laid out the way the Splice desktop app lays it out (`sounds/packs/<Pack>/...`). Browse, filter, audition, layer samples in time with each other, and collect the ones that work together.

No install, no server, no account. Nothing is uploaded: the page reads the audio files in place on your disk.

Not affiliated with or endorsed by Splice.

## Use it

1. Open **https://brianshano.github.io/splice-sample-explorer/** in Chrome or Edge.
2. Click **Choose folder…** and pick your Splice folder, the one that contains `sounds`. Any folder of audio files works.
3. Click a sample to hear it, press **+** to add it to the stack, or press **Surprise me** for an instant starting point.

Not sure where your Splice folder is? In the Splice desktop app, open Preferences (the icon at the top right) and click **Go to folder**.

The list appears first and waveforms fill in behind it. The page remembers the folder, so next time your library opens by itself, including anything you have downloaded since. Chrome may ask you to allow access again: choose **Allow on every visit** to stop it asking.

Other browsers can open a folder too, but you have to choose it on each visit.

To install it as a desktop app, open the hosted page in Chrome or Edge and click **Install app** in the header (or the install icon in the address bar). Once installed it opens in its own window and works offline.

Tempo, key, pack and instrument tags are read from file and folder names, for example `JH3_90_keys_loop_cold_Amin.wav` becomes 90 bpm, A minor, keys.

## What it does

- **Filter** by type (loop, one-shot or songstarter), BPM range with optional half/double time, key with optional relative major/minor, pack, tags and free-text search.
- **Audition** with a click or the arrow keys. Click a waveform to start from that point.
- **Stack** several samples and play them together at one tempo. Loops are time-stretched to the stack tempo with pitch unchanged; one-shots retrigger every ¼ to 4 bars. Each layer has volume, mute and solo, and the stack warns about key clashes.
- **Audition with the stack**: while the stack plays, anything you audition plays in time with it.
- **Swap** one layer for a random sample from the current filtered list, keeping the same kind where possible, with a Back button to undo.
- **Find matches** for a sample or for the whole stack, or let **Surprise me** build a random stack that fits together. It follows the filters you have set, or a style you pick (hip hop, jazz, and so on).
- **Transpose one-shots** by up to an octave, or hit **Fit key** to move one into the stack's key.
- **Ask Claude for new sounds**: the stack has a button that copies a description of what is playing. Paste it into Claude Code with the Splice connector connected, and Claude searches Splice for sounds that fit and builds a Splice stack for you to audition.
- **Explore a pack**: click a pack name to see everything you have from it, or use the `#` menu to open the whole pack, or similar sounds, on splice.com.
- **Organise** with favourites, your own labels, and named groups with a colour and notes. Save a stack as a group, play a group as a stack, or copy a group's file paths.
- **Drag** rows onto the stack, or onto a group to add them to it.
- **Mixdown a group to MP3**: one click renders a group as a looping MP3 of about 30 to 90 seconds, tempo-matched without changing pitch, to send to a collaborator. Needs Chrome or Edge.
- **Export a group to a folder**, for example inside your Ableton User Library, so the samples show up in your DAW's browser as one set. Needs Chrome or Edge.
- **Themes**: six colour themes, in the Theme menu in the header.

### Keyboard

| Key | Action |
|---|---|
| `↑` `↓` | Move and audition |
| `Space` | Play / stop |
| `Shift`+`Space` | Play / stop the stack |
| `Enter` | Add to stack |
| `F` | Favourite |
| `S` | Surprise me |
| `M` | Find matches |
| `L` | Labels and groups |
| `/` | Search |

## Searching Splice for sounds you don't own

Sample Explorer only works with files already on your disk. To explore the Splice catalogue, see [Splice Finder](claude/README.md): a separate, experimental page you publish privately inside Claude, which uses your own Splice connector. It needs a Claude account and Claude Code, not an API key.

## Advanced: bake in an index

Most people do not need this. It is for using Splice's own tempo, key and tag data instead of what file names give.

`build.py` writes a copy of the page, `Sample Explorer.html`, into your Splice folder with the sample index built in:

```
python3 build.py ~/Splice
```

Run that in a terminal from a copy of this repository, with the path to your own Splice folder. The copy it writes is complete in itself: open it from your Splice folder, with no folder prompt. On macOS it uses the Splice desktop app's own local database (opened read-only) for BPM, key, type and tags. Re-run it after downloading new samples. It needs Python 3 and nothing else.

## Advanced: turn groups into MP3s in bulk

Each group has a **Mixdown MP3** button in the page. To render every group at once, `mixdown.py` does the same from the command line: it renders each saved group to an MP3 of about 45 seconds, mixed the way the page plays it (loops stretched to the group's tempo and repeated). Handy for sending ideas to a collaborator.

```
python3 mixdown.py --root ~/Splice --data sample-explorer-data.json --out mixdowns
```

`--data` is the file written by **Save to folder**, or one made with **Export**. Add group names to render only those, and `--seconds 60` for a longer mix. It needs Python 3 and [ffmpeg](https://ffmpeg.org).

## Good to know

- Favourites, labels and groups are stored in the browser. The first time you save a group, the page asks whether to keep them in a folder or just in the browser. Choosing a folder (Chrome or Edge), or clicking **Save to folder…** later, also writes every change to `sample-explorer-data.json`. Choose your Splice folder and the file goes in its `presets` folder; any other folder works too. The page reloads from that file if the browser's storage is ever cleared. **Export** and **Import** move the same data between machines.
- The Groups tab keeps a list of earlier saves you can restore.
- Sync between layers is approximate (tens of milliseconds). It is meant for judging whether sounds fit, not as a replacement for a DAW.
- Loops can change tempo without changing pitch, but only one-shots can be transposed.
- Waveforms are drawn for `.wav` files. Other formats play but show a flat line.

## More from the maker

- **[LoopTube](https://looptube.xyz)**: loop any section of a YouTube video or an uploaded audio file, with independent pitch and tempo control. A free practice tool for musicians.
- **[muso.fm](https://muso.fm)**: hand-picked independent and community internet radio stations, free to stream with no sign-up.

## Licence

MIT. See [LICENSE](LICENSE).
