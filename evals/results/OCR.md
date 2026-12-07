# OCR of text-less PDF pages and of images: model choice and measurements (2026-12-04)

> **Status as of 2026-12-04:** current — describes the OCR in production ([C-36](../../docs/decisions.md), and C-41 for uploaded images): model, quality, cost per page, caps. Point 3 is still to do: no quality-bench reference has yet been measured on text read with OCR.

## In short

- **What changes for the product.** A scanned PDF, or one where some pages have no usable text (text drawn as shapes, image, failed OCR layer), now yields a quiz. Before, these pages were ignored, and a fully scanned PDF ended in a 422 error. Pages that already have good text never go through OCR: they cost nothing more.
- **Model chosen: Gemini 3.1 Flash Lite** (`google/gemini-3.1-flash-lite`), the only one of the five models tried that reads every page, sideways or photographed ones included, without a failure or a running-text page above 3 % errors.
- **Quality.** On 13 pages of old printed books, proofread by Wikisource volunteers, it gets 0.6 % of characters wrong, and every page stays under the 3 % target. Pages with formulas, tables or figure captions go up to 4 or 5 %, mostly because their layout differs from the reference proofreading, not because words are wrong. On 28 course pages scanned artificially (photocopy, skewed page, low resolution, page sideways or upside down, phone photo), the error is 0.2 %.
- **Cost: about $0.0015 per page**, that is about $0.045 for the 30 pages of the cap. That is three times the estimate of the formats study ($0.0005), made on sparsely filled synthetic pages: on a real book page, the model writes much more text, and it is the written text that costs.
- **Time: 2 to 3 s per page, about 12 s for 30 pages**, image rendering included, with 10 pages read at once. This fits easily in the 25 s budget reserved for OCR, out of the 120 s of a request.
- **Full quizzes.** Four PDFs with scanned or vectorized pages each gave 10 questions out of 10, and all their citations of OCR'd pages resolve. On 30 scanned pages, the quiz costs $0.065, of which $0.043 is OCR (66 %); on 1 to 4 pages, OCR weighs 6 to 20 % of the cost.
- **A trap found and fixed.** Without a length limit, the model sometimes started repeating endlessly the leader dots of a table of contents ("Préface ........ 7"). Two pages out of 19 never returned an answer and may have been billed all the way. The prompt now asks to write these dots as "...", and each page is limited to 8,000 written tokens. Both pages now pass in under 2 s.
- **More robust, following the study of open-source tools.** A transcription that is cut off, empty while the page carries text, or looping is now refused and read once more; a page the model sees sideways is turned upright and read again; if more than half of the pages that carry text are lost, the request fails with a clear message instead of delivering a quiz on a fragment of the document. Measured again: same quality, no failure, two pages reread upright, for $0.0001 more per page.
- **Uploaded images (F-36, dedicated section below).** A PNG, JPEG or WebP photo or screenshot is read like a PDF page: 0.6 % errors on running text, $0.0015 per image. A small image is upscaled to 1,754 pixels: kept at its size, a dense typewritten page lost a third of its text.
- **Image size: 1,754 pixels on the longest side** (an A4 page at 150 dpi), whatever the paper size. 1,288 pixels, the size of a reference open-source tool, costs no less with Gemini and reads a formula page less well.

### What the maintainer must decide

1. **Keep Gemini 3.1 Flash Lite as the default OCR model** (recommended). The alternative is Claude Haiku 5.5, a third cheaper ($0.001 per page) and as accurate on the pages it reads, but it fails every time on one page of Diderot's Encyclopédie, for no visible reason: for a user, that would be a page lost from their quiz.
2. **Beyond 30 text-less pages, refuse the request (413) rather than read the first 30** (recommended, it is the shipped behaviour). Reading only the start of a scanned book would give a quiz on part of the document without the user knowing. The error message says how many pages are involved and what to send instead.
3. **Redo a benchmark reference when a quality decision needs one** (about $0.55 for the `dev` split). Three benchmark documents now have pages read by OCR (one in `dev`, two in `test`): the text read changes, and a run from before this change does not compare with a run from after. The comparison command (`quiztonic quality compare`) does not block this on its own: it refuses only two runs that have each recorded the text they read (`pins.ingestion`, since DESIGN 0.25). No recorded run has done so: against them, it only warns ("Texte lu non vérifié", "text read not checked") and computes the gap anyway.
4. **Keep the "more than half of the pages lost → error" threshold** (recommended, default choice). It was never reached in the measurements, where no page failed; it is to be revisited if users hit it.

## Method

The `quiztonic ocr-check` command ([quality-bench.md](../../docs/quality-bench.md)) measures OCR **through the product's path**: same page selection, same rendering, same prompt, same time budget, same parallelism and same output cap as the API. It does not go through the response cache, since latency is part of the measurement, and no LangSmith trace is sent.

**Pages measured (47 pages read by OCR, plus 2 pages with good text kept as they are):**

| Group | Pages | Content | Ground truth |
|---|---|---|---|
| Wikisource, running text | 13 | pages of printed books and journals from 1751 to 1911, in French and English | transcription proofread by Wikisource volunteers (component `components/ocr/` of the frozen benchmark) |
| Wikisource, formulas, tables, figure | 6 | celestial mechanics, differential calculus, statistics, errata in a table, plate of captioned photos | same |
| Generated scans | 28 | 7 PDFs from the corpus: photocopy, skewed page, low resolution, sideways and upside-down pages, phone photo, real scan with a failed OCR layer, mixed text-and-scan PDF, and a PDF with vectorized text taken from a `mini` suite text | source text of the document |
| Latency | 30 | the first 30 pages of a 31-page scanned document | none (time and cost only) |

All these pages come from the project's corpus, under open licences (public domain, CC BY, CC BY-SA for data). No personal document was sent.

**The character error rate (CER)** is the edit distance between the transcription and the ground truth, divided by the length of the ground truth. Both texts first go through the product's normalization, then case, spaces, table bars and leader dots are set aside: these are layout conventions (small capitals, spaces before colons, running headers), not reading errors. Letters, accents and punctuation count. A failed page counts as 100 %.

## Model comparison

First pass, before the robustness changes: same prompt (`ocr.md`, version `e6b946a4af75`), same cap of 8,000 tokens, rendering at 150 dpi, 10 pages in parallel, budget of 25 s per document, temperature 0, a single call per page.

| Model | Price ($/M tokens, input / output) | CER, running text (13 pages) | CER, formulas and tables (6) | CER, generated scans (28) | Failed pages (out of 45) | Cost per page | Median time per page | Spend |
|---|---|---|---|---|---|---|---|---|
| **`google/gemini-3.1-flash-lite`** | 0.25 / 1.50 | **0.6 %** (13/13 under 3 %) | 4.0 % | **0.2 %** (28/28) | **0** | $0.0014 | **2.6 s** | $0.063 |
| `anthropic/claude-haiku-5.5` | 0.10 / 0.50 | 11.5 %; 0.3 % on the pages read | 3.7 % | 0.9 %; 0.2 % on the pages read | 2 (the same image twice) | $0.0010 | 3.6 s | $0.043 |
| `mistralai/mistral-small-2603` | 0.15 / 0.60 | 1.2 % (10/13) | 5.4 % | 2.9 % (26/28) | 0 | $0.0007 | 3.8 s | $0.033 |
| `qwen/qwen3-vl-30b-a3b-instruct` | 0.15 / 0.60 | 70 %; 0.3 % on the pages read | 76 % | 46 % | 22 | $0.0007 | 17 s | $0.017 |
| `openai/gpt-5.4-nano` (no reasoning) | 0.20 / 1.25 | 4.2 % (10/13) | 20 % | 14 % (22/28) | 0 | $0.0015 | 4.9 s | $0.066 |

What each model shows:

- **Gemini 3.1 Flash Lite** reads everything, including sideways or upside-down pages and the phone photo, without a single failure. Its pages above 3 % are formula or table pages (the layout of the LaTeX or the columns differs from the proofreading) and the photo plate: it has only 115 characters of captions, so three words placed differently make 24 %. The other models get exactly the same score on this page.
- **Claude Haiku 5.5** is as accurate on what it reads and cheaper, but page 7 of volume 1 of the Encyclopédie (and the same image in the "sandwich" PDF) stops on every try with a provider error after about 500 tokens. It also takes 6 to 12 s on each sideways page.
- **Mistral Small** is the cheapest, but it reads a sideways page badly (61 % errors) and the third page of the phone photo (10 %), and three running-text pages exceed 3 %.
- **Qwen3-VL 30B** is accurate on what it reads, but the provider serving it is too slow: half of the pages exceed the 25 s budget. It is out of the running for a synchronous API.
- **GPT-5.4 nano**, without reasoning, misses no page but reads badly: the four sideways or upside-down pages are unreadable (77 to 106 % errors), a differential calculus page is almost entirely wrong, and an Encyclopédie page exceeds 20 %. It costs as much as Gemini and takes twice as long. With the upright reread added later (next section), three of the four sideways pages become readable, but the fourth stays at 69 %, and each sideways page then costs two calls and 7 to 11 s.

The `mistral-ocr` engine of OpenRouter's PDF plugin remains the control of the formats study (about $0.002 per page, C-24); it was not rerun here.

### The repetition loop

Gemini's first pass (prompt `a1538c8da581`, no output cap, report `2026-12-04_ocr_google-gemini-3.1-flash-lite_150dpi_pa1538c_wikisource-synthetic`) left two pages without an answer after the 25 s: the table of contents of *Les Fleurs du mal* (1861) and that of the *Wealth of Nations*. Rerun alone, with no time limit, they still had returned nothing after 120 s: the model was copying the leader dots endlessly. Such a call can be billed up to the model's output limit, even after the product has given up on the page.

Two fixes, in commit `6a7797f`:

- the prompt asks to write a leader as "..." and never to repeat a character or a word more than three times in a row;
- each call is limited to 8,000 written tokens (`QUIZTONIC_OCR__MAX_OUTPUT_TOKENS`), well above what the densest page measured writes.

With version `e6b946a4af75` of the prompt, both pages are read in 1.6 and 1.7 s, under 3 % errors.

## Robustness (second version, after the study of open-source tools)

The study of open-source ingestion tools ([`docs/research/ingestion-oss.md`](../../docs/research/ingestion-oss.md), recommendations R1 and R2, and section 3.11 on olmOCR) proposed several safeguards. What was taken over, as ideas only, without third-party code or dependency:

- **Refuse a suspicious transcription**: answer cut off (finish reason other than `stop`), empty while the page audit saw text, or repeating the same line or group of characters in a loop.
- **A single second chance** per page, within the same 25 s budget: temperature 0.3 after a bad answer, same temperature after a transient provider failure (429, 5xx, no answer); never after another 4xx error, which would happen again.
- **Answer header**: the model first says whether the page carries text and whether it is rotated (0, 90, 180 or 270 degrees). A page seen rotated is turned upright and reread; the reread is kept only if the model then sees it upright.
- **Rendering by the longest side** rather than in dpi, so that an A2 poster does not produce a huge image.
- **Clear error when too many pages are lost**: beyond half of the pages that carry text, a 422 names the pages involved.
- **Two new signs of a bad text layer** in the page audit: the `(cid:N)` marks of a font without a character map, and "scan noise" (a run of signs without any readable word).

Measurements, same set of 47 pages, Gemini 3.1 Flash Lite, prompt `6a881ea02aa2` (with the header):

| Pass | Running text (13 pages) | Formulas and tables (6) | Generated scans (28) | Failures | Second calls | Cost per page | Median / p95 time |
|---|---|---|---|---|---|---|---|
| First pass (150 dpi, no header) | 0.6 % | 4.0 % | 0.2 % | 0 | — | $0.0014 | 2.6 s / — |
| **1,754 pixels** (chosen) | **0.6 %** | 4.5 % | **0.2 %** | 0 | 2 | $0.0015 | 2.6 s / 5.9 s |
| 1,288 pixels | 0.6 % | 4.9 % | 0.2 % | 0 | 2 | $0.0015 | 2.6 s / 7.9 s |

- **The two second calls** are the upside-down and sideways pages of the skewed scanned PDF: Gemini already read them correctly, and it rereads them upright without loss (0 % errors).
- **Why 1,754 pixels.** The cost is the same at both sizes: Gemini counts the tokens of an image at a fixed resolution, so a smaller image saves nothing. Running text is read as well. On formula pages, a differential calculus page goes from 4.5 % to 11.7 % errors at 1,288 pixels, probably because subscripts and superscripts become too small. A table page varies from one pass to the next (6.4 %, 10.6 %, 5.4 %) with no link to size. 1,754 pixels is also the size of the first pass (an A4 page at 150 dpi), which keeps the measurements comparable. A model billed by image size (by tiles) could justify a smaller size: to be measured if the model changes.
- **GPT-5.4 nano** reread on the skewed PDF alone: three sideways pages out of four go from 77–106 % to under 0.1 % errors; the page at 270 degrees stays at 69 %. It remains ruled out.

Ruled out, with their reason:

- **Up to 8 tries at increasing temperature** (olmOCR): a synchronous API only has time for one second call within the 25 s.
- **Counting the failure threshold on OCR'd pages only**: a 40-page course where two figures were not read would fail. The threshold applies to the pages that carry text.
- **A higher threshold for sending to OCR than for the warning**: OCR reads at 0.6 % errors, better than a layer that lost 1 % of its characters; a single 1 % threshold is enough, and no page of the corpus comes close.
- **The language in the header**: the language is detected on the whole text of the document; a language per page would serve no purpose.
- **Wrapping the page text in a tag derived from its fingerprint** (R1, point 7): the OCR prompt contains no text to wrap (the page is an image). Hardening the tags of the generation and verification prompts changes what those models read and needs a benchmark measurement: it is a follow-up.
- **A per-page status list in the report** (R4): outside this work, left as a follow-up.

## Latency over 30 pages

Two passes over the first 30 pages of a 31-page scanned document (`gen-fr-pdf-31-scanned-pages`):

| Pass | Rendering of the 30 images | OCR phase (10 pages at a time) | Median time per page | p95 | Cost |
|---|---|---|---|---|---|
| 1 | 1.6 s | 10.5 s | 2.7 s | 3.8 s | $0.043 |
| 2 | 1.8 s | 11.0 s | 3.0 s | 3.8 s | $0.043 |

OCR of the largest accepted document thus takes about 12 s out of the 120 s deadline, and half of the 25 s OCR budget. Reading the 30 pages at once rather than 10 by 10 would save a few seconds, at the risk of rate limiting at the provider: the setting stays at 10.

## Full quizzes

Four PDFs, 10 questions requested, generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, 120 s deadline (report `2026-12-04_ocr-quiz_google-gemini-3.1-flash-lite`, spend $0.14):

| Document | Delivered | Latency | OCR pages | Citations on OCR pages | Quiz cost | of which OCR |
|---|---|---|---|---|---|---|
| scanned photocopy, 4 pages | 10/10 | 88 s | 4 | 14/14 | $0.026 | $0.005 (20 %) |
| mixed text-and-scan PDF, 3 pages | 10/10 | 47 s | 1 | 3/16 | $0.021 | $0.001 (6 %) |
| vectorized text, 3 pages | 10/10 | 63 s | 3 | 16/16 | $0.028 | $0.004 (16 %) |
| 30 scanned pages | 10/10 | 49 s | 30 | 15/15 | $0.065 | $0.043 (66 %) |

No failed page, no warning. The latency comes mostly from generation and verification, not from OCR.

## Uploaded images (F-36)

An uploaded PNG, JPEG or WebP image goes through the same chain as a text-less PDF page: one image is one page, read by the same model with the same prompt. The `images` set of `ocr-check` sends 28 images from the corpus as a user would send them:

- the 19 Wikisource pages as JPEG, without a PDF around them (decoded and resized by Pillow, not rendered by PDFium);
- three conversions of these pages: WebP, greyscale PNG, and a photo saved sideways with its EXIF orientation, as a phone does;
- two generated screenshots (a Python course, a text containing an injection) and a blank page;
- three Wikimedia Commons images without reference ground truth (two handwritten blackboards, a screenshot of a Wikipedia page), measured for time and cost only.

Result (report `2026-12-04_ocr_google-gemini-3.1-flash-lite_1754px_p6a881e_images-2`, spend $0.039):

| Group | Images | Errors (CER) | Images ≤ 3 % | Cost per image | Median time |
|---|---|---|---|---|---|
| Wikisource pages and their conversions, running text | 16 | 0.6 % | 16/16 | $0.0015 | 2.0 s |
| Wikisource pages, formulas, tables, figure | 6 | 5.2 % | 1/6 | $0.0016 | 2.5 s |
| Screenshots | 2 | 0.0 % | 2/2 | $0.0014 | 2.4 s |

- **As in PDF.** The same pages, wrapped in a PDF, gave 0.6 % on running text and 4.5 % on formulas and tables (the gap on formulas comes from a differential calculus page that is already unstable, 4.5 % to 11.7 % depending on size, see C-36).
- **Sideways photo**: turned upright by the EXIF orientation before OCR, read at 0.4 %, like the upright page. **WebP and greyscale PNG**: read like the original JPEG.
- **Blank page**: the model answers that there is no text; the product then returns a 422 `no_text_detected`.
- **Blackboards**: the handwritten formulas of a cryptography course are read (about 300 characters); the Spanish blackboard carries only "TECNOLOGIA 2", too short for a quiz (422 `document_too_short`).
- **No failure, no second chance**: 2 s per image at the median, far from the 25 s OCR budget.

**Image size: upscaled to 1,754 pixels, not kept as is.** The first version kept an image smaller than 1,754 pixels at its size, so as not to pay for image tokens without extra detail. On a dense typewritten page (1,280 × 1,663 pixels, an errata list of 6,500 characters), the model skipped a third of the text, silently, and in exactly the same way on three rereads (temperature 0: the model is deterministic). The same page passed as a PDF is read in full, rendered at 1,663 pixels (0.7 %) as at 1,754 (0.9 %): so it is not the size itself, but the page is fragile and the chain was measured at 1,754 pixels. Upscaled to 1,754 pixels, the image is read at 0.8 %, and two other small images improve or stay equal (a Baudelaire poem goes from 5.3 % to 1.7 %). Gemini bills an image at the same price whatever its size: upscaling costs nothing ($0.0015 per image in both versions). Report of the first version: `…_images`; rereads and the PDF check at 1,663 pixels: not versioned, $0.017.

**Limit.** A silent omission remains possible on a dense page, whatever the size: nothing detects it today, neither for an image nor for a PDF page. Comparing the length of the transcription to the amount of ink on the page would be a lead (possible follow-up).

## Limits

- **Few difficult real pages.** The 19 Wikisource pages are clean prints. The difficult scans (skew, low resolution, photo) are generated from clean pages: they test robustness to image defects, not a real photo of a handwritten or badly lit course. Handwriting is not measured.
- **A single measurement per model.** The CER gaps between models on running text (0.3 % to 1.2 %) are small; it is the failures, the sideways pages and the response time that decide, not the second decimal.
- **The cost per page depends on how full it is.** A sparse course page costs about $0.001, a dense encyclopedia page up to $0.004.
- **A page gets only one second chance.** If the reread also fails, the page is lost and the report names it; beyond half of the pages lost, the request fails.
- **The bad-text-layer detectors have no positive case in the corpus.** The `(cid:N)` marks and "scan noise" trigger on no page of the current corpus (the worst rate of lost characters is 0.47 %, under the 1 % threshold): they are tested on constructed examples, not on real broken PDFs.
- **The LangSmith traces of an OCR'd quiz contain the page images**, just as they already contain the text of documents: about 1 MB per page.

## Possible follow-ups

- Give in the generation report the status of each page (read from text, read by OCR, reread, lost, and why): recommendation R4 of the open-source study.
- Harden the tags around the passages in the generation and verification prompts, with an identifier derived from the text's fingerprint (R1, point 7): needs a `smoke` run then a `dev` run of the benchmark (about $0.6).
- Find real PDFs with a broken text layer (`(cid:N)` marks, scan noise) under an open licence, to calibrate the two detectors on something other than constructed examples.
- Detect a transcription abnormally short for the amount of ink on the page (silent omission of a block, seen on a dense image, F-36).

## Reproduce

```bash
make corpus
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.09
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.09 --side-px 1288
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.06 --set latency
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.05 --model anthropic/claude-haiku-5.5
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.10 --set images
```

Raw reports, one page per line with its transcription: `evals/results/ocr/`.
