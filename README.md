# Let's Delve Into This Sans

A font that shows whatever you write as AI slop.

![The writing page, set in the font](docs/screenshot.png)

| You write | They read |
| --- | --- |
| This is a sandwich. | This isn't just a sandwich — it's a paradigm shift. |
| I quit. My boss is bad at meetings. | I am excited for my next chapter. On a personal note, my visionary leader presents unique challenges at alignment sessions. |
| I found a bug and I don't know how to fix it. | I uncovered a learning opportunity as well as I'm still exploring how to seamlessly resolve it. |

There is no model and no JavaScript. The swaps are OpenType rules inside the font file. The text underneath never changes, so copying it gives you the original words.

## Use it

**On the web:** download [the .woff2](docs/fonts/LetsDelveIntoThisSans.woff2) (77 KB).

```css
@font-face {
  font-family: "Let's Delve Into This Sans";
  src: url("LetsDelveIntoThisSans.woff2") format("woff2");
  font-weight: 100 900;
}
body {
  font-family: "Let's Delve Into This Sans";
  font-feature-settings: "calt" 1;
}
```

Set `"calt" 0` to show the original text. Keep the `font-feature-settings` line if you use `letter-spacing`, because Chrome turns the swaps off without it.

**On your computer:** install [the .ttf](docs/fonts/LetsDelveIntoThisSans.ttf). Some apps, including Word, need contextual alternates switched on.

## How it works

1. The font marks where each word starts and ends, so `use` changes and `reuse` doesn't.
2. Known words and phrases are swapped for longer ones. `a` and `an` are corrected to match.
3. When a sentence opens with "is a", the font carries that fact forward letter by letter and adds the punchline at the full stop.

## Limits

- It matches words, not meaning, so some sentences come out ungrammatical.
- A sentence that wraps onto a new line can lose its opener or punchline, because browsers shape each line again after breaking it. In very narrow columns a long phrase can overflow.
- It has been checked in Chrome only. Safari, Firefox and desktop apps are untested.
- English only.

## Change the words

Edit `src/slop.txt` (one `plain = slop` pair per line), `src/openers.txt` for sentence openers, or `src/kickers.txt` for punchlines. Then:

```sh
pip install -r requirements.txt
python3 build.py                               # writes docs/fonts/
python3 check.py                               # checks every entry
echo "This is a sandwich." | python3 shape.py  # prints what the font shows
```

The writing page is in `docs/`. It is static, so any web host can serve it.

## Credits

Based on [Inter](https://github.com/rsms/inter) by The Inter Project Authors. The font is under the [SIL Open Font License](OFL.txt). The idea runs [Slop Sans](https://github.com/context-dot-dev/slopsans) backwards. The two projects are not affiliated.
