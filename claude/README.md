# Splice Finder

An experimental page that explores the Splice catalogue from inside Claude, using your own Splice connector. Starting from sounds you already have results for, you can:

- open any result on Splice to listen to it,
- find sounds **similar** to one you like,
- **pick** a few results and find sounds that **fit with them** in key (Splice says how many semitones to shift each one).

**Known limit: searching by description may be blocked.** The page has a search box, but for the maker's account Splice's connector refused description search from a page ("tool is not available to you on this connector"), even though the same search works when Claude Code runs it. If that happens for you, ask Claude Code to search Splice, then paste its results into the page's "Start from sounds you already have" box and carry on from there.

It only searches. It never downloads a sound or spends credits.

Not affiliated with or endorsed by Splice or Anthropic.

## What you need

- A Claude account that can publish artifacts and use connectors.
- A Splice account, with the **Splice connector** connected in Claude (Settings › Connectors).
- [Claude Code](https://claude.com/claude-code), to publish your copy.

You do **not** need an API key. The page runs on your Claude login and your own Splice connection.

## Why you publish your own copy

A page that talks to a connector can't be shared publicly, and it should not be: it acts with the viewer's own Splice account. So there is no public link to this page. Each person publishes a private copy that only they can open.

## Publish your copy

1. Download `splice-finder.html` from this folder.
2. Open Claude Code in the folder you saved it to and ask:

   > Publish splice-finder.html as a private artifact. It needs the mcp capability for my Splice connector, with the tools describe_a_sound, find_similar_sounds and find_compatible_sounds.

3. Open the link Claude gives you. The first search asks you to allow the page to use your Splice connector.

## Good to know

- **Listening happens on Splice.** Pages inside Claude can't play audio from other sites, so each result has a "Listen on Splice" link that opens the sound in a new tab.
- Your searches go to Splice through your Claude account, the same as if you asked Claude in a chat.
- If a search fails with a message about the connector, check that Splice is still connected under Settings › Connectors.

## More from the maker

[Sample Explorer](../README.md) for the samples you already own, [LoopTube](https://looptube.xyz) for practising along to YouTube, and [muso.fm](https://muso.fm) for independent radio.
