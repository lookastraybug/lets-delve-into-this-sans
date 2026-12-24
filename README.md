<div align="center">

<a href="https://delvesans.straybug.com">
<picture>
<source media="(prefers-color-scheme: dark)" srcset="media/readme-dark.png">
<img alt="You type: This is a sandwich. The font shows: This isn't just a handcrafted sandwich. It's the future." src="media/readme-light.png" width="840">
</picture>
</a>

# Let's Delve Into This Sans

A font that rewrites whatever you type as AI slop.

**[Try it](https://delvesans.straybug.com)** &nbsp;&nbsp; [Download .ttf](https://github.com/lookastraybug/lets-delve-into-this-sans/raw/main/docs/fonts/LetsDelveIntoThisSans.ttf) &nbsp;&nbsp; [Download .woff2](https://github.com/lookastraybug/lets-delve-into-this-sans/raw/main/docs/fonts/LetsDelveIntoThisSans.woff2)

</div>

| You type | They read |
| --- | --- |
| This is a bug. | This isn't just an edge case. It's a paradigm shift. |
| I hate this meeting. | I have a nuanced relationship with this strategic sync. Full stop. |
| I quit. The job is boring. | I am excited for my next chapter. The opportunity is refreshingly low-key. |

There is no AI model and no JavaScript in the font. The swaps are OpenType rules inside the file. The text underneath never changes, so copying it gives you the original words.

It knows about 1,800 words and phrases and has over 4,000 ways to make them worse. Repeat yourself and it picks a different one.

## Use it

**On a website**

```css
@font-face {
  font-family: "Let's Delve Into This Sans";
  src: url("LetsDelveIntoThisSans.woff2") format("woff2");
}
.slop {
  font-family: "Let's Delve Into This Sans";
  font-feature-settings: "calt" 1;
}
```

Set `"calt" 0` to show the original text. Keep the `font-feature-settings` line if you use `letter-spacing`, because Chrome turns the swaps off without it.

**On your computer**

Install the .ttf. Some apps, including Word, need contextual alternates switched on.

## How it works

1. **Find the words.** The font marks where each word starts and ends, so `use` changes and `reuse` doesn't.
2. **Work out the role.** "The plan" is a noun and "we plan" is a verb, so they get different slop. If the font can't tell, it leaves the word alone.
3. **Keep count.** Every space carries a hidden number from 0 to 11 that moves on with each word. That number picks which version of a swap you see.
4. **Remember the sentence.** After "isn't just a", every letter carries a hidden mark until the full stop, where the font adds the punchline.
5. **Tidy up.** `a` and `an` are corrected to match the new word.

## Limits

- **Wrapping.** Browsers shape each line separately, so a sentence that wraps can lose its opener or punchline. Safari also measures words before they're swapped, so ordinary wrapped paragraphs can run past their edge there. [`docs/editor.js`](docs/editor.js) shows how the website gets around this, by measuring and breaking lines itself.
- **Grammar.** It looks at neighbouring words, not meaning, so some sentences come out odd.
- **Coverage.** English only, in one weight.

## Change the words

All the vocabulary is in [`src/slop.txt`](src/slop.txt), one entry per line:

```
problem = pain point; challenge; growth opportunity; obstacle
```

Then rebuild. It takes about a minute.

```sh
pip install -r requirements.txt
python3 build.py                               # writes docs/fonts/
python3 check.py                               # checks every entry
echo "This is a sandwich." | python3 shape.py  # prints what the font shows
```

New entries are welcome as pull requests.

## Licence

The font, and the copy of Inter it is built from, are under the [SIL Open Font License 1.1](OFL.txt). Everything else here is under the [MIT License](LICENSE).

Based on [Inter](https://github.com/rsms/inter) by The Inter Project Authors. The idea runs [Slop Sans](https://github.com/context-dot-dev/slopsans) by Context.dev backwards. The two projects are not affiliated.
