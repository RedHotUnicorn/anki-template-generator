# Vocabulary Card Design Research

**Research pass:** 2026-12-19  
**Purpose:** establish a reference base and evidence-aware design direction before another Vocabulary Starter implementation experiment.

This document records inspectable external references, what was actually checked, what is worth adapting, what is not, and the limits of the learning-science evidence. It is not approval of a visual concept or a production design.

## 1. Executive synthesis

The previous Editorial Dictionary / Study Sheet A/B test was too shallow. It changed surface treatment while leaving the same component sequence and the same weak information hierarchy in place. It therefore answered "open blocks or one grouped surface?" rather than "what should the learner see, in what order, and why?"

The next redesign should begin from the **learning job of each piece of information**, not from the current component list.

Provisional hierarchy:

1. **Answer / meaning** — the feedback the learner came to check after retrieval.
2. **Usage evidence** — a clear, natural example that shows the word in context, with the target occurrence made easy to notice.
3. **Form and pronunciation context** — grammatical information and audio close to the word or sentence it belongs to.
4. **Additional memory/context material** — mnemonics, media, etymology, related content; secondary unless the specific note makes it essential.

This is a research-informed design hypothesis, not a proven optimal layout. Learning-science studies support retrieval practice, informative contexts, and reducing extraneous material in some learning settings. They do **not** establish that a specific border, panel, font, or card layout improves Anki retention.

## 2. What the current experiments taught us

### The A/B experiment did not test different information architectures

Both recent Back concepts retained the same structure:

- repeated large Term;
- separate Meaning list;
- separate Example list;
- Mnemonic;
- Rich Content.

Concept A mostly removed component surfaces; Concept B put a shared surface around Meaning and Example. Neither changed which information was primary, nor how the learner should interpret the relationship between the fields.

The visual result was cleaner but still felt like a row of components. The experiment was not a sufficient test of the product-level design question.

### Specific issues to carry forward

- The repeated Term on Back should orient the learner, not automatically dominate the answer again.
- The answer needs a clear reveal moment. The learner should immediately recognise the meaning/translation they were trying to retrieve.
- A usage example should be visually connected to the learning target, including an obvious emphasis on the target word inside the sentence.
- Section controls should stay in the same header row as the corresponding section label, right-aligned and visually secondary. Preserve the 44px touch target.
- Active-section indication is functional orientation feedback. It must remain visible on Back and must not be erased by cosmetic surface resets.
- Avoid decorative rules, accent rails, colored fills, and labels unless they communicate grouping, hierarchy, state, or meaning.
- Rich Content is not always "extra": an image, audio clip, or explanatory fragment may be central to a particular note. Its role must depend on content, not only on component type.

## 3. Reference shortlist

The status column is deliberate. "Page inspected" means the text/content of the live page or repository README was opened. "Image inspected" means an actual preview/screenshot was visible in this research pass. A link to an asset does not mean the whole product or every responsive state was tested.

### A. Dictionary and language-reference products

| Reference | Inspection status | Useful pattern to adapt | Do not copy / limitations |
|---|---|---|---|
| [Oxford Advanced Learner's Dictionary — decide](https://www.oxfordlearnersdictionaries.com/us/definition/english/decide) · [Oxford entry screenshot: danger](https://www.oupjapan.co.jp/sites/default/files/contents/kidsclub/ms/images/20230509/danger.png) | Live entry text inspected; OALD screenshot inspected | Headword and POS are distinct; pronunciation has its own compact line; word family is related but separate; definition is numbered; usage patterns and examples sit directly under the relevant sense. This is the strongest structure reference. | A full dictionary entry has much more data and a much longer reading task than a 10-second Anki review. Don't reproduce its navigation chrome or dense subentries. |
| [Oxford — picture vocabulary feature](https://www.oxfordlearnersdictionaries.com/about/pictures) | Official page text inspected | An image belongs at the relevant sense, not in a generic media gallery; one image can connect related vocabulary. Useful for the rule that media should sit near the information it explains. | Some cards have no image; never reserve a large image area by default. |
| [Cambridge English–German entry: entry](https://dictionary.cambridge.org/dictionary/english-german/entry) | Dictionary result text inspected; browser could not open this exact entry page in this pass; separate Cambridge screenshot visible | Bilingual numbered senses, POS/pronunciation, translations, and corpus-style examples demonstrate a compact bilingual entry. | The retrieved example page is not guaranteed to match every current client rendering state. Treat as a content-structure reference, not a pixel reference. |
| [Linguee](https://www.linguee.com/) · [example screenshot](https://enreas.com/assets/images/2019/06/linguee.png) | 2019 screenshot image inspected; live interface not inspected in this pass | Side-by-side source/translation example pairs make correspondence explicit. Helpful for understanding why a sentence and its translation should be visually close. | The screenshot is old and the web product is built for corpus search, not rapid flashcard review. Don't imitate its dense two-column source list. |
| [Cambridge Dictionary — entry screenshot](https://1.bp.blogspot.com/-fSknmkLXtSQ/XpXu7OMg62I/AAAAAAAAA1Y/Z2GL3cZi3QYt_IbJwb_AGmXcYL6lHG1SwCLcBGAsYHQ/s1600/cambridge_top_free_online_dictionaries_englishearbooster.jpg) | Screenshot image inspected; screenshot comes from a third-party article and may represent an older interface | Headword, POS, pronunciation and example hierarchy can be seen in one compact entry. | Third-party screenshot, not a current Cambridge design specification. Verify against live Cambridge pages before borrowing details. |
| [Oxford word-family and sense screenshot: home](https://forum.freemdict.com/uploads/default/original/3X/b/1/b197b288d284ef273675bf8ef6803a495e7f854b.jpeg) | Screenshot image inspected; third-party forum host | The headword, POS, CEFR level, audio, senses and examples are differentiated mostly through typography and indentation. | Screenshot is a hosted copy and the captured version may be dated. Borrow hierarchy, not exact colors/icons. |

### B. Anki templates and real card examples

| Reference | Inspection status | Useful pattern to adapt | Do not copy / limitations |
|---|---|---|---|
| [Ankite](https://github.com/Swiddis/Ankite) · [screenshots folder](https://github.com/Swiddis/Ankite/tree/main/screenshots) · [example screenshot](https://github.com/Swiddis/Ankite/raw/main/screenshots/catppuccin-violet.png) | README and screenshot directory inspected; repository describes language-learning focus, color variables, light/dark consistency, mobile support, and Literata. A screenshot from the prior research pass was also reviewed. | Strong typographic voice with a small design-token system; reusable CSS and explicit light/dark behavior. Useful visual reference for restraint and typography. | Do not copy its centered composition, image backgrounds, or bundled-font assumptions. Our cards must work with variable content and no installed Literata. |
| [Prettify](https://github.com/pranavdeshai/anki-prettify) · [Minimal preview screenshot](https://cdn.buymeacoffee.com/uploads/project_updates/2022/05/cfb44d0528f0959cc8b9bea2d733eb86.png) | Project/theme description and Minimal preview image inspected | Clear left alignment, reading rhythm, low-ornament treatment, and a simple card boundary. Useful as a readability reference. | Its demo content is generic QA and includes navigation/tag context that our vocabulary card does not need. Do not equate "minimal" with absence of hierarchy. |
| [Maple Anki Template](https://github.com/liuzikai/Maple-Anki-Template) | README and project structure inspected; sample APKG is available but was not imported/rendered in Anki during this pass | Three card modes (Recite, Spelling, Dictation), vocabulary-specific fields, audio, POS, automatic target-word emphasis in examples, light/dark support. Most useful as a product/interaction reference. | It is explicitly optimised for macOS/iOS; project says other platforms may not display correctly. Inspect sample deck before borrowing exact visuals. |
| [PrettyYomitanCards](https://github.com/99-Knots/PrettyYomitanCards) | README, setup and CSS variables inspected; demo screenshot not re-inspected in this pass. A prior research pass described the screenshot as a vivid purple/gradient treatment. | Useful anti-reference for data overload and for selectively revealing dictionary material; the repository explicitly tries to avoid overwhelming cards by hiding optional Yomitan sections until requested. | Its default magenta base color, gradients, tab system, Yomitan/AnkiConnect dependency and large data volume are not a fit to copy. It is an integration-specific, Japanese-dictionary-oriented template. |
| [Anki Word Wizard Template](https://github.com/ankiwords/anki-word-wizard-template) · [assets folder](https://github.com/ankiwords/anki-word-wizard-template/tree/master/assets) | README inspected; front/back image assets are linked but the raw screenshots were not accessible through the browser in this pass | A finished dictionary-style note type with an importable demo APKG and clearly documented Front/Back examples. A useful candidate to inspect manually. | Visual details not verified here. Do not cite it as an inspected design until the screenshots/sample deck are opened. |
| [Anki Minimal Language Learning Template](https://github.com/chaosarium/anki-minimal-language-learning-template) · [Comprehension preview](https://github.com/leonluleonlu/anki-minimal-language-learning-template/blob/master/media/Comprehension.png) | README inspected; source image link not accessible in this pass | Explicitly explores separate comprehension, reverse/recollection, and spelling card types; proposes collapsing some secondary fields. Useful to question whether one note should produce different prompts. | Claims such as "images are processed faster" in the README are not accepted as evidence. Project states it was tested on macOS only. Collapsing definitions/examples by default adds interaction cost and must be justified. |
| [German Vocab Anki](https://github.com/woody8657/German-Vocab-Anki) · [preview folder](https://github.com/woody8657/German-Vocab-Anki/tree/main/preview) | README and feature description inspected; preview assets not visually inspected | Word-only Front to test article/gender recall; Back reveals gender, example sentence with target highlighted, grammar data and TTS. Especially relevant to German noun learning. | Very small project and platform validation is limited. Gender color can be meaningful, but should not become an arbitrary rainbow taxonomy. |
| [FREQ60K / MWLD decks](https://github.com/5mdld/anki-english-60k-decks) | README inspected | Atomic cards: one card per definition/sense, frequency-based ordering, examples, audio, translations. Important reference for the *information model*, not just styling. | This is a deck/content model rather than a universal template. It can multiply cards for polysemous words; whether that is preferable is a product decision. |
| [ÜBERDeck](https://uberdeck.gumroad.com/l/vrpoe) · [annotated Back screenshot](https://public-files.gumroad.com/uw74rned02iod9de9r3yv5g3qy69) | Annotated Back screenshot inspected | A single German verb entry groups word type, word, useful forms, valency, translation, example, audio, usage note and external lookup links. Shows how linguistic information can be prioritised and annotated. | Screenshot is a commercial product image; it is annotated and cropped, not an unaltered review-state capture. Avoid its information density and annotation arrows in the actual card. |
| [Modernize default card templates — Anki Forum](https://forums.ankiweb.net/t/modernize-default-card-templates-for-readability-revised-proposal-and-technical-details/54669) · [example screenshot](https://us1.discourse-cdn.com/flex002/uploads/anki2/optimized/3X/6/9/694fa4180ffa8a9e8d0b768a375aa8ee3c1d74c3_2_486x500.jpeg) | Proposal text and screenshot inspected | Demonstrates that a clear Q/A division, start-aligned text, a restrained divider and predictable reading width can be enough. | It is a basic translation card, not a rich vocabulary note. Use as a restraint/readability baseline, not a full feature model. |

### Shortlist ranking

1. **Oxford Advanced Learner's Dictionary** — strongest reference for lexical information architecture and meaningful grouping.
2. **Maple Anki Template** — strongest reference for turning one vocabulary record into distinct retrieval tasks and for target-word highlighting/audio.
3. **Ankite** — strongest visual reference for restrained typography and tokenised light/dark styling.
4. **FREQ60K / MWLD** — strongest reference for deciding whether multiple senses belong on one review card.
5. **Linguee** — strongest reference for keeping translation and authentic example correspondence together, where a true correspondence exists.
6. **German Vocab Anki** — useful language-specific example for gender recall and target emphasis.
7. **Prettify Minimal** — useful baseline for restrained spacing/alignment, not a lexical model.
8. **Anki Word Wizard** — candidate for further visual inspection; page and sample APKG are accessible, but raw screenshot not reviewed here.
9. **Anki Minimal Language Learning** — useful ideas on card modes/progressive detail, but its own claims are not evidence and platform validation is narrow.
10. **ÜBERDeck** — useful vocabulary-data grouping and form/valency fields; too dense to copy.
11. **Cambridge Dictionary / Linguee** — useful bilingual dictionary patterns, but only partially inspected / screenshots may be dated.
12. **Anki readability proposal** — useful neutral typography baseline, not a complete vocabulary design.

## 4. Learning-science evidence: what it does and does not say

### Retrieval practice and answer feedback

- Rowland (2014), *The effect of testing versus restudy on retention: a meta-analytic review of the testing effect*, [PubMed](https://pubmed.ncbi.nlm.nih.gov/25150680/), [DOI](https://doi.org/10.1037/a0037559). The review supports an advantage for testing over restudy; its abstract highlights larger benefits for effortful initial recall than for recognition, while giving limited support to the idea that semantic elaboration alone explains the effect.
- Adesope, Trevisan & Sundararajan (2017), *Rethinking the Use of Tests: A Meta-Analysis of Practice Testing*, [SAGE](https://journals.sagepub.com/doi/10.3102/0034654316689306). The meta-analysis concludes that practice tests generally outperform restudy and other non-testing conditions, with effect sizes moderated by test and study characteristics.
- Pan & Rickard (2018), *Transfer of Test-Enhanced Learning: Meta-Analytic Review and Synthesis*, [PubMed](https://pubmed.ncbi.nlm.nih.gov/29733621/), [DOI](https://doi.org/10.1037/bul0000151). The analysis included 192 transfer effect sizes from 122 experiments (N=10,382) and reported an overall transfer effect of d=0.40 relative to a non-testing re-exposure condition. Transfer varied with response congruency, elaborated retrieval and initial test performance.

**Design implication [interpretation]:** Front should preserve a real retrieval opportunity. Back is the correction/feedback state: the answer should be easy to locate and verify. The findings do not establish that the answer must be a large title, a colored panel, or the first literal DOM element.

### Context and L2 vocabulary

- Webb (2008), *The Effects of Context on Incidental Vocabulary Learning*, [ERIC record](https://eric.ed.gov/?id=EJ815123), [full text PDF](https://files.eric.ed.gov/fulltext/EJ815123.pdf), [Reading in a Foreign Language record](https://nflrc.hawaii.edu/rfl/item-detail/178). Japanese university EFL learners encountered target words in contexts with different amounts of contextual information. Higher-information contexts produced significantly higher scores on meaning tests; the number of encounters was more related to knowledge of form.

**Design implication [interpretation]:** the quality and informativeness of an example matters. A sentence should make the intended use inferable, and the target occurrence should be easy to notice. The study involved incidental learning through reading, not the exact micro-layout of an Anki Back; it does not prove that the Example section must precede the Definition.

- Webb, Yanagisawa & Uchihara (2020), *How Effective Are Intentional Vocabulary-Learning Activities? A Meta-Analysis*, [Wiley](https://onlinelibrary.wiley.com/doi/10.1111/modl.12671). It compares word-focused activities including flashcards, word lists, writing and fill-in-the-blanks, and reports that gains on immediate tests declined on delayed tests, with substantial variation by activity and conditions.

**Design implication [interpretation]:** do not treat one attractive card view as a guarantee of long-term learning. Retention depends on the review task and schedule, not just the Back layout.

### Mnemonics and elaboration

- Dunlosky et al. (2013), *Improving Students' Learning With Effective Learning Techniques*, [SAGE full article](https://journals.sagepub.com/stoken/rbtfl/Z10jaVH/60XQM/full), [DOI](https://doi.org/10.1177/1529100612453266). The review rated keyword mnemonics low in general utility because benefits are restricted to some materials/conditions, require effort to create/decode, and may not produce durable benefits. The review does **not** show that all self-generated associations, explanations or memory cues are useless.

**Design implication [interpretation]:** Mnemonic should not automatically compete with the main answer. But it should not be hidden solely because "mnemonics are bad"; determine whether the particular field contains a keyword mnemonic, an explanatory association, a personal reminder or something else.

### Cognitive load and multimedia organisation

- Fiorella & Mayer, chapter on coherence, signaling, redundancy and contiguity in *The Cambridge Handbook of Multimedia Learning*, [Cambridge University Press](https://www.cambridge.org/core/books/abs/cambridge-handbook-of-multimedia-learning/principles-for-reducing-extraneous-processing-in-multimedia-learning-coherence-signaling-redundancy-spatial-contiguity-and-temporal-contiguity-principles/CD5B7AE1279A9AB81F8EEBB53DBEC86E). The chapter reports support for removing extraneous material and placing corresponding visual/verbal material near each other in multimedia learning tasks; signaling can help highlight the organisation of essential material.

**Design implication [interpretation]:** reduce decoration that has no informational role; keep a target word close to the example/audio/media that explains it; use restrained, meaningful cues. These are multimedia-learning principles, not direct tests of Anki CSS. They do not prove that borders, surfaces or section rules are good or bad in isolation.

### Anki-specific constraints

- [Anki manual — Hint fields](https://docs.ankiweb.net/templates/fields.html#hint-fields). Anki explicitly cautions that making the answer too easy can reduce the likelihood of later remembering it in real use; hints should be used with the minimum-information principle in mind.
- [Anki manual — Card types](https://docs.ankiweb.net/getting-started.html#card-types). Multiple card types can be generated from the same note, so the retrieval prompt can vary without necessarily duplicating the underlying note.
- [Anki manual — templates and fields](https://docs.ankiweb.net/manual/templates/fields.html). Official reference for Front/Back behaviour, fields, hints and answer checking.

## 5. Critical data-model constraint

The current Component Mode configuration has distinct repeatable components for Definition and Example. Their lists are independent. There is no guaranteed 1:1 relationship such as Definition 2 ↔ Example 2.

Therefore:

- Do not display them as paired numbered senses unless the data model explicitly supplies that relationship.
- It is safe to place Meaning and Examples within one broader visual region or one overall "entry" because they both support understanding of the headword.
- It is not safe to imply that the currently displayed example illustrates the currently displayed definition when no relation exists.
- If sense-specific pairings become a product requirement, treat that as a separate content-model decision; do not smuggle it into CSS.

This is a hard design boundary for the first concept pass.

## 6. Working hypotheses for the new design

These are hypotheses to test in design artefacts, not settled requirements:

1. **Make the answer the Back's main event.** The repeated headword is a compact orientation anchor; the meaning/gloss is the answer the learner came to verify.
2. **Connect meaning to usage without inventing data relationships.** Keep the example spatially close to the core answer, emphasise the target word inside the sentence, and let the section label/control row be compact.
3. **Treat additional material by semantic role, not component name.** A mnemonic may be secondary; an image or media explanation can be primary when it conveys essential meaning.
4. **Use hierarchy before decoration.** Scale, weight, measure, indentation and whitespace first. A surface or rule must communicate grouping or state.
5. **Keep the review loop efficient.** Do not add a click just to make the Back look sparse. Progressive disclosure is a candidate for optional detail, not a default excuse to hide useful feedback.
6. **Preserve controls as integrated section navigation.** Step/expand controls are right-aligned on the same row as the relevant label, visually muted, with 44px minimum hit areas.
7. **Preserve functional orientation.** Active-section marker remains on Front and Back, tracks the same section navigation and is not reset by styling rules.
8. **Design for real content variation.** Use a short word, a long German compound, a short gloss, a multi-line definition, multiple examples, optional audio/image/HTML, and empty optional fields.
9. **Keep cross-client constraints visible.** Avoid hover-only disclosure; test tap targets, webview-safe audio, reduced motion, narrow widths and Night Mode.
10. **Do not assume Literata is the design solution.** It is a candidate display voice, not the information architecture.

## 7. Decisions still open

- Should a concise translation/gloss take precedence over a target-language definition when both are available?
- Is the current Definition list multiple explanations of one sense, or genuinely different senses? The card design should not assume either without a representative data sample.
- Should one note with several meanings become one card with a list, or separate cards per sense? FREQ60K is a useful reference, but not proof that atomic senses are always better.
- Are examples a list of independent contexts or are some intended to correspond to specific definitions?
- Which Rich Content is essential learning material versus supplementary reference?
- Should a learner see all available definitions/examples on reveal, or use compact one-at-a-time navigation? Existing controls must remain; the review cost of each interaction should be considered.

## 8. Sources and inspection log

This is a living reference index. If a link is unavailable, outdated or only partially inspected, that limitation is stated above; do not treat the list as a claim that every external interface has been tested on every platform.

Research source URLs:
- Rowland 2014: https://pubmed.ncbi.nlm.nih.gov/25150680/
- Adesope et al. 2017: https://journals.sagepub.com/doi/10.3102/0034654316689306
- Pan & Rickard 2018: https://pubmed.ncbi.nlm.nih.gov/29733621/
- Webb 2008: https://eric.ed.gov/?id=EJ815123
- Webb et al. 2020: https://onlinelibrary.wiley.com/doi/10.1111/modl.12671
- Dunlosky et al. 2013: https://journals.sagepub.com/stoken/rbtfl/Z10jaVH/60XQM/full
- Fiorella & Mayer: https://www.cambridge.org/core/books/abs/cambridge-handbook-of-multimedia-learning/principles-for-reducing-extraneous-processing-in-multimedia-learning-coherence-signaling-redundancy-spatial-contiguity-and-temporal-contiguity-principles/CD5B7AE1279A9AB81F8EEBB53DBEC86E
- Anki hint field / minimum information: https://docs.ankiweb.net/templates/fields.html#hint-fields
