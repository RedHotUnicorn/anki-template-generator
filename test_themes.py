"""Tests for manifest-backed Component Mode v4 theme assembly."""

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from anki_template_generator.themes import (
    ThemeError,
    available_themes,
    get_theme,
    load_theme_stylesheet,
)


class ThemeTests(unittest.TestCase):
    def test_packaged_themes_are_currently_available(self):
        self.assertEqual(available_themes(), ("aubade", "editorial"))

    def test_theme_manifest_is_validated_and_exposes_immutable_features(self):
        theme = get_theme("editorial")
        self.assertEqual(theme.name, "Editorial")
        self.assertEqual(theme.base_stylesheets, ("base.css", "night-mode.css"))
        self.assertEqual(theme.feature_stylesheets["content"], ("content-v4.css",))
        self.assertEqual(theme.feature_stylesheets["relation"], ("relation-v4.css",))
        self.assertEqual(theme.feature_stylesheets["reorder"], ("reorder-v4.css",))
        self.assertEqual(theme.feature_stylesheets["answer"], ("answer-v4.css",))
        self.assertEqual(theme.feature_stylesheets["reveal"], ("reveal-v4.css",))
        self.assertEqual(theme.feature_stylesheets["anki_cloze"], ("cloze-v4.css",))
        self.assertEqual(theme.feature_stylesheets["randomized_cloze"], ("cloze-v4.css",))
        with self.assertRaises(TypeError):
            theme.feature_stylesheets["answer"] = ()

    def test_aubade_manifest_registers_all_current_features(self):
        theme = get_theme("aubade")
        self.assertEqual(theme.name, "Aubade")
        self.assertEqual(theme.base_stylesheets, ("base.css", "night-mode.css"))
        self.assertEqual(theme.feature_stylesheets["content"], ("content-v4.css",))
        self.assertEqual(theme.feature_stylesheets["relation"], ("relation-v4.css",))
        self.assertEqual(theme.feature_stylesheets["reorder"], ("reorder-v4.css",))
        self.assertEqual(theme.feature_stylesheets["answer"], ("answer-v4.css",))
        self.assertEqual(theme.feature_stylesheets["reveal"], ("reveal-v4.css",))
        self.assertEqual(theme.feature_stylesheets["anki_cloze"], ("cloze-v4.css",))
        self.assertEqual(theme.feature_stylesheets["randomized_cloze"], ("cloze-v4.css",))

    def test_aubade_content_styles_are_scoped_and_cover_all_content_shapes(self):
        css = load_theme_stylesheet(
            "aubade",
            features=("content",),
            scope_class="atg-aubade-content-test",
        )
        for selector in (
            ".atg-v4-content--focus .atg-v4-content__body",
            ".atg-v4-content--prompt .atg-v4-content__body",
            ".atg-v4-content__list",
            ".atg-v4-content__table",
            ".atg-v4-content__previous",
            ".atg-v4-content__next",
            ".atg-v4-content__expand",
            ".atg-v4-content__counter",
        ):
            self.assertIn(selector, css)
        self.assertIn(".anki-component-card.atg-aubade-content-test .atg-v4-content", css)
        self.assertIn("box-shadow: var(--atg-button-shadow-offset)", css)
        self.assertIn("@media (max-width: 34rem)", css)
        self.assertNotIn("__ATG_CARD_SCOPE__", css)

    def test_content_theme_lists_remove_unordered_markers_but_preserve_order(self):
        for theme_name in ("editorial", "aubade"):
            with self.subTest(theme=theme_name):
                css = load_theme_stylesheet(
                    theme_name,
                    features=("content",),
                    scope_class=f"atg-{theme_name}-list-test",
                )
                self.assertIn("ul.atg-v4-content__list", css)
                self.assertIn("list-style: none", css)
                self.assertIn("ol.atg-v4-content__list", css)
                self.assertIn("ol.atg-v4-content__list .atg-v4-content__item::marker", css)

    def test_aubade_content_uses_one_structural_language_not_a_boxed_shell(self):
        css = load_theme_stylesheet(
            "aubade",
            features=("content",),
            scope_class="atg-aubade-content-shell-test",
        )
        self.assertIn("border: 0;", css)
        self.assertIn(".atg-v4-content ~ .atg-v4-content", css)
        self.assertIn(".atg-v4-content__expand", css)
        self.assertIn(".atg-v4-content__previous", css)
        self.assertIn(".atg-v4-content__next", css)
        self.assertNotIn("box-shadow:", css.split(".atg-v4-content__expand {", 1)[0])

    def test_content_expand_controls_remain_secondary_in_both_themes(self):
        for theme in ("editorial", "aubade"):
            css = load_theme_stylesheet(
                theme,
                features=("content",),
                scope_class="atg-{}-content-expand-test".format(theme),
            )
            with self.subTest(theme=theme):
                self.assertIn(".atg-v4-content__expand", css)
                self.assertIn("font-weight: 500;", css)
                if theme == "aubade":
                    self.assertIn("box-shadow: none;", css)
                    self.assertIn("background: transparent;", css)
                else:
                    self.assertIn("color: var(--atg-color-text-muted);", css)

                scope_selector = r"\.anki-component-card\.atg-[A-Za-z0-9_-]+"
                shared_controls = re.search(
                    scope_selector + r" \.atg-v4-content__previous,\s*"
                    + scope_selector + r" \.atg-v4-content__next,\s*"
                    + scope_selector + r" \.atg-v4-content__expand\s*\{([^}]*)\}",
                    css,
                )
                self.assertIsNotNone(shared_controls)
                self.assertIn("font-size: var(--atg-font-size-label);", shared_controls.group(1))

                glyph_controls = re.search(
                    r"/\* Chevron (?:labels|glyphs).*?\*/\s*"
                    + scope_selector + r" \.atg-v4-content__previous,\s*"
                    + scope_selector + r" \.atg-v4-content__next\s*\{([^}]*)\}",
                    css,
                    flags=re.DOTALL,
                )
                self.assertIsNotNone(glyph_controls)
                self.assertNotIn(".atg-v4-content__expand", glyph_controls.group(0))
                self.assertIn("font-size: 1.35rem;" if theme == "editorial" else "font-size: 1.2rem;", glyph_controls.group(1))

    def test_content_stepper_uses_centered_arrow_glyph_typography_in_both_themes(self):
        expected_font_sizes = {"editorial": "1.35rem", "aubade": "1.2rem"}
        for theme, font_size in expected_font_sizes.items():
            css = load_theme_stylesheet(
                theme,
                features=("content",),
                scope_class="atg-{}-content-stepper-test".format(theme),
            )
            with self.subTest(theme=theme):
                self.assertIn(".atg-v4-content__previous", css)
                self.assertIn(".atg-v4-content__next", css)
                self.assertIn("min-width: 44px;", css)
                self.assertIn("font-size: {};".format(font_size), css)
                self.assertIn("line-height: 1;", css)
                self.assertNotIn("__ATG_CARD_SCOPE__", css)

    def test_v3_expand_controls_are_flat_and_muted(self):
        css = (
            ROOT / "src" / "anki_template_generator" / "assets"
            / "themes" / "editorial" / "repeatable.css"
        ).read_text(encoding="utf-8")
        self.assertIn("[data-anki-expand-controls]", css)
        self.assertIn("color: var(--atg-color-control-muted);", css)
        self.assertIn("font-weight: 500;", css)
        self.assertIn("font-size: var(--atg-font-size-label);", css)

    def test_aubade_relation_styles_cover_front_navigation_overview_and_results(self):
        css = load_theme_stylesheet(
            "aubade",
            features=("relation",),
            scope_class="atg-aubade-relation-test",
        )
        for selector in (
            ".atg-v4-relation__question-text",
            ".atg-v4-relation__option.is-selected",
            ".atg-v4-relation__option.is-focused",
            ".atg-v4-relation__overview-row.is-current",
            ".atg-v4-relation__result--correct",
            ".atg-v4-relation__result-link.is-missing",
            ".atg-v4-relation__result.is-focused",
            ".atg-v4-relation__message",
        ):
            self.assertIn(selector, css)
        self.assertIn(".anki-component-card.atg-aubade-relation-test .atg-v4-relation", css)
        self.assertIn("box-shadow: var(--atg-button-shadow-offset) var(--atg-button-shadow-offset) 0 var(--atg-color-border-strong)", css)
        self.assertIn("@media (max-width: 34rem)", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertNotIn("__ATG_CARD_SCOPE__", css)

    def test_aubade_reorder_styles_are_scoped_and_cover_interaction_and_evaluation(self):
        css = load_theme_stylesheet(
            "aubade",
            features=("reorder",),
            scope_class="atg-aubade-reorder-test",
        )
        for selector in (
            ".atg-v4-reorder__row.is-focused",
            ".atg-v4-reorder__row[aria-current=\"true\"]",
            ".atg-v4-reorder__value[aria-pressed=\"true\"]",
            ".atg-v4-reorder__handle:active",
            ".atg-v4-reorder__result-row.is-correct",
            ".atg-v4-reorder__result-row.is-incorrect",
            ".atg-v4-reorder__expected",
            ".atg-v4-reorder__message",
        ):
            self.assertIn(selector, css)
        self.assertIn(".anki-component-card.atg-aubade-reorder-test .atg-v4-reorder", css)
        self.assertIn("box-shadow: var(--atg-button-shadow-offset) var(--atg-button-shadow-offset) 0 var(--atg-color-border-strong)", css)
        self.assertIn("@media (max-width: 34rem)", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertNotIn("__ATG_CARD_SCOPE__", css)

    def test_aubade_answer_styles_cover_input_and_evaluation_states(self):
        css = load_theme_stylesheet(
            "aubade",
            features=("answer",),
            scope_class="atg-aubade-answer-test",
        )
        for selector in (
            ".atg-v4-answer__prompt",
            ".atg-v4-answer__input:focus",
            '.atg-v4-answer__feedback[data-state="correct"]',
            '.atg-v4-answer__feedback[data-state="incorrect"]',
            '.atg-v4-answer__feedback[data-state="unanswered"]',
            '.atg-v4-answer__feedback[data-state="invalid_pattern"]',
            ".atg-v4-answer__storage-warning",
        ):
            self.assertIn(selector, css)
        self.assertIn(".anki-component-card.atg-aubade-answer-test .atg-v4-answer", css)
        self.assertIn("box-shadow: var(--atg-button-shadow-offset) var(--atg-button-shadow-offset) 0 var(--atg-color-border-strong)", css)
        self.assertIn("@media (max-width: 34rem)", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertNotIn("__ATG_CARD_SCOPE__", css)

    def test_aubade_reveal_styles_cover_progressive_disclosure_states(self):
        css = load_theme_stylesheet(
            "aubade",
            features=("reveal",),
            scope_class="atg-aubade-reveal-test",
        )
        for selector in (
            '.atg-v4-reveal[data-atg-active-section="true"]',
            ".atg-v4-reveal__button",
            ".atg-v4-reveal__button:focus-visible",
            ".atg-v4-reveal__button:disabled",
            ".atg-v4-reveal__value",
            ".atg-v4-reveal__counter",
            ".atg-v4-reveal__error",
            ".atg-v4-reveal__noscript",
        ):
            self.assertIn(selector, css)
        self.assertIn(".anki-component-card.atg-aubade-reveal-test .atg-v4-reveal", css)
        self.assertIn("--atg-reveal-glyph-shadow-offset: 2px;", css)
        self.assertIn(
            "box-shadow: var(--atg-reveal-glyph-shadow-offset) "
            "var(--atg-reveal-glyph-shadow-offset) 0 var(--atg-color-border-strong)",
            css,
        )
        self.assertIn(
            "box-shadow: calc(var(--atg-reveal-glyph-shadow-offset) + 1px) "
            "calc(var(--atg-reveal-glyph-shadow-offset) + 1px) 0 var(--atg-color-border-strong)",
            css,
        )
        self.assertIn("box-shadow: none;", css)
        self.assertIn("@media (max-width: 34rem)", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertNotIn("__ATG_CARD_SCOPE__", css)

    def test_aubade_cloze_styles_cover_native_and_randomized_rendering(self):
        css = load_theme_stylesheet(
            "aubade",
            features=("anki_cloze", "randomized_cloze"),
            scope_class="atg-aubade-cloze-test",
        )
        for selector in (
            ".anki-component-card--front .cloze",
            ".anki-component-card--back .cloze",
            ".atg-v4-random-cloze",
            ".atg-v4-random-cloze__output",
            ".atg-v4-random-cloze__fallback",
            '.atg-v4-random-cloze[data-atg-v4-error="true"] .atg-v4-random-cloze__output',
        ):
            self.assertIn(selector, css)
        self.assertIn(
            ".anki-component-card.atg-aubade-cloze-test.anki-component-card--front .cloze",
            css,
        )
        self.assertIn("border-bottom: 2px solid var(--atg-color-accent-strong)", css)
        self.assertIn("@media (max-width: 34rem)", css)
        self.assertEqual(css.count("Component Mode v4 Cloze"), 1)
        self.assertNotIn("__ATG_CARD_SCOPE__", css)


    def test_aubade_night_palette_and_control_shadow_tokens_match_design_contract(self):
        css = load_theme_stylesheet(
            "aubade",
            features=(
                "content", "relation", "reorder", "answer", "reveal",
                "anki_cloze", "randomized_cloze",
            ),
            scope_class="atg-aubade-contract-test",
        )
        self.assertIn("--atg-color-border-strong: #4a5869", css)
        self.assertIn("--atg-color-border: #3b4652", css)
        self.assertIn(
            "box-shadow: var(--atg-button-shadow-offset) "
            "var(--atg-button-shadow-offset) 0 var(--atg-color-border-strong)",
            css,
        )
        self.assertNotIn("box-shadow: 3px 3px 0", css)
        self.assertIn(
            "box-shadow: calc(var(--atg-button-shadow-offset) + 1px) "
            "calc(var(--atg-button-shadow-offset) + 1px) 0 var(--atg-color-border-strong)",
            css,
        )

    def test_base_stylesheet_is_scoped_and_excludes_opt_in_feature_styles(self):
        css = load_theme_stylesheet("editorial", scope_class="atg-theme-test")
        self.assertIn(".anki-component-card.atg-theme-test", css)
        self.assertIn("--atg-color-text:", css)
        self.assertIn("night_mode", css)
        self.assertNotIn(".atg-v4-content", css)
        self.assertNotIn(".atg-v4-relation", css)
        self.assertNotIn(".atg-v4-reorder", css)
        self.assertNotIn(".atg-v4-answer", css)
        self.assertNotIn(".atg-v4-reveal", css)
        self.assertNotIn(".atg-v4-cloze", css)
        self.assertNotIn("__ATG_CARD_SCOPE__", css)

    def test_feature_stylesheets_are_manifest_ordered_and_deduplicated(self):
        css = load_theme_stylesheet(
            "editorial",
            features=("reveal", "answer", "relation", "reorder", "content", "relation", "reorder", "answer"),
            scope_class="atg-feature-test",
        )
        self.assertLess(css.index(".atg-v4-content"), css.index(".atg-v4-relation"))
        self.assertLess(css.index(".atg-v4-relation"), css.index(".atg-v4-reorder"))
        self.assertLess(css.index(".atg-v4-reorder"), css.index(".atg-v4-answer"))
        self.assertLess(css.index(".atg-v4-answer"), css.index(".atg-v4-reveal"))
        self.assertEqual(css.count("Component Mode v4 Content"), 1)
        self.assertEqual(css.count("Component Mode v4 Relation"), 1)
        self.assertEqual(css.count("Component Mode v4 Reorder"), 1)
        self.assertEqual(css.count("Component Mode v4 Answer"), 1)
        self.assertIn(".anki-component-card.atg-feature-test .atg-v4-content", css)
        self.assertIn(".anki-component-card.atg-feature-test .atg-v4-relation", css)
        self.assertIn(".anki-component-card.atg-feature-test .atg-v4-reorder", css)
        self.assertIn(".anki-component-card.atg-feature-test .atg-v4-answer", css)
        self.assertIn(".anki-component-card.atg-feature-test .atg-v4-reveal", css)

    def test_relation_layout_is_single_column_and_result_status_aligns_with_prompt(self):
        for theme in ("editorial", "aubade"):
            css = load_theme_stylesheet(
                theme,
                features=("relation",),
                scope_class="atg-{}-relation-layout-test".format(theme),
            )
            with self.subTest(theme=theme):
                self.assertIn(
                    "grid-template-columns: minmax(0, 1fr);",
                    css,
                )
                self.assertNotIn("repeat(auto-fit", css)
                self.assertIn(".atg-v4-relation__option.is-selected", css)
                self.assertIn(".atg-v4-relation__option.is-focused", css)
                self.assertIn(".atg-v4-relation__result {", css)
                self.assertIn("grid-template-columns: minmax(0, 1fr) auto;", css)
                self.assertIn("grid-column: 1 / -1;", css)
                self.assertIn("grid-column: 2;", css)
                self.assertIn("min-height: var(--atg-control-min-height)", css)
                self.assertIn(
                    ".anki-component-card.atg-{}-relation-layout-test .atg-v4-relation".format(theme),
                    css,
                )
                self.assertNotIn("__ATG_CARD_SCOPE__", css)
                if theme == "aubade":
                    self.assertIn("border-radius: 0;", css)
                    self.assertIn("box-shadow: var(--atg-button-shadow-offset)", css)
                    self.assertIn("outline-offset: var(--atg-focus-offset);", css)
                else:
                    self.assertNotIn("box-shadow: var(--atg-button-shadow-offset)", css)
                    self.assertIn("outline-offset: var(--atg-focus-offset);", css)

    def test_reorder_grips_match_44px_target_in_both_themes(self):
        for theme in ("editorial", "aubade"):
            css = load_theme_stylesheet(
                theme,
                features=("reorder",),
                scope_class="atg-{}-reorder-grip-test".format(theme),
            )
            with self.subTest(theme=theme):
                self.assertIn(".atg-v4-reorder__handle", css)
                self.assertIn("width: 2.75rem;", css)
                self.assertIn("min-width: 2.75rem;", css)
                self.assertIn("min-height: 2.75rem;", css)
                self.assertIn(".anki-component-card.atg-{}-reorder-grip-test".format(theme), css)
                self.assertNotIn(".atg-v4-reorder__counter", css)
                summary_rules = css.split(".atg-v4-reorder__summary {", 1)[1].split("}", 1)[0]
                expected_rules = css.split(".atg-v4-reorder__expected-label {", 1)[1].split("}", 1)[0]
                self.assertIn("text-transform: uppercase;", summary_rules)
                self.assertNotIn("text-transform:", expected_rules)
                if theme == "aubade":
                    self.assertIn("box-shadow: var(--atg-button-shadow-offset)", css)
                    self.assertIn("border-radius: 0;", css)
                else:
                    self.assertNotIn("box-shadow: var(--atg-button-shadow-offset)", css)

    def test_answer_input_remains_primary_and_feedback_stays_inline(self):
        for theme in ("editorial", "aubade"):
            css = load_theme_stylesheet(
                theme,
                features=("answer",),
                scope_class="atg-{}-answer-hierarchy-test".format(theme),
            )
            with self.subTest(theme=theme):
                for selector in (
                    ".atg-v4-answer__prompt",
                    ".atg-v4-answer__input",
                    ".atg-v4-answer__input::placeholder",
                    ".atg-v4-answer__feedback",
                    "data-state",
                ):
                    self.assertIn(selector, css)
                self.assertTrue(
                    "min-height: 44px;" in css
                    or "min-height: var(--atg-control-min-height)" in css
                )
                self.assertIn(".anki-component-card.atg-{}-answer-hierarchy-test".format(theme), css)
                if theme == "aubade":
                    self.assertIn("box-shadow: var(--atg-button-shadow-offset)", css)
                    self.assertIn("border-radius: 0;", css)
                else:
                    self.assertNotIn("box-shadow:", css)

    def test_reveal_stepper_has_two_equal_touch_targets_in_both_themes(self):
        for theme in ("editorial", "aubade"):
            css = load_theme_stylesheet(
                theme,
                features=("reveal",),
                scope_class="atg-{}-reveal-stepper-test".format(theme),
            )
            with self.subTest(theme=theme):
                self.assertIn(".atg-v4-reveal__previous", css)
                self.assertIn(".atg-v4-reveal__button", css)
                self.assertIn("grid-template-columns: 44px minmax(0, 1fr) 44px;", css)
                self.assertIn("width: 44px;", css)
                self.assertIn("min-height: 44px;", css)
                self.assertIn(".atg-v4-reveal__body", css)
                self.assertIn(".anki-component-card.atg-{}-reveal-stepper-test".format(theme), css)
                if theme == "aubade":
                    self.assertIn("width: 30px;", css)
                    self.assertIn("height: 30px;", css)
                    self.assertIn(
                        "box-shadow: var(--atg-reveal-glyph-shadow-offset) "
                        "var(--atg-reveal-glyph-shadow-offset) 0 var(--atg-color-border-strong)",
                        css,
                    )
                    self.assertIn("box-shadow: none;", css)
                else:
                    self.assertNotIn("box-shadow: 2px 2px 0", css)
                    self.assertNotIn("var(--atg-button-shadow-offset)", css)
                self.assertNotIn("__ATG_CARD_SCOPE__", css)

    def test_cloze_emphasis_remains_inline_and_native_randomized_share_theme_language(self):
        editorial = load_theme_stylesheet(
            "editorial",
            features=("anki_cloze", "randomized_cloze"),
            scope_class="atg-editorial-cloze-contract-test",
        )
        aubade = load_theme_stylesheet(
            "aubade",
            features=("anki_cloze", "randomized_cloze"),
            scope_class="atg-aubade-cloze-contract-test",
        )
        for theme, css in (("editorial", editorial), ("aubade", aubade)):
            with self.subTest(theme=theme):
                self.assertIn(".anki-component-card--front .cloze", css)
                self.assertIn(".anki-component-card--back .cloze", css)
                self.assertIn(".atg-v4-random-cloze__output", css)
                self.assertIn(".atg-v4-random-cloze__fallback", css)
                self.assertIn(".atg-v4-random-cloze[data-atg-v4-error", css)
                self.assertIn(".anki-component-card.atg-{}-cloze-contract-test".format(theme), css)
                self.assertIn(".anki-component-card.atg-{}-cloze-contract-test.anki-component-card--front .cloze".format(theme), css)
                self.assertNotIn("__ATG_CARD_SCOPE__", css)
        self.assertIn("border-radius: 0;", editorial)
        self.assertIn("border-radius: 0;", aubade)
        self.assertIn("border-bottom: 1px solid var(--atg-color-accent-border);", editorial)
        self.assertIn("border-bottom: 1px solid var(--atg-color-accent-border);", aubade)

    def test_relation_styles_cover_front_overview_and_result_states(self):
        css = load_theme_stylesheet(
            "editorial",
            features=("relation",),
            scope_class="atg-relation-test",
        )
        for selector in (
            ".atg-v4-relation__question-text",
            ".atg-v4-relation__option.is-selected",
            ".atg-v4-relation__option.is-focused",
            ".atg-v4-relation__overview-row",
            ".atg-v4-relation__result--correct",
            ".atg-v4-relation__result-link.is-missing",
            ".atg-v4-relation__result.is-focused",
        ):
            self.assertIn(selector, css)
        self.assertIn(".anki-component-card.atg-relation-test .atg-v4-relation", css)
        self.assertIn("min-height: var(--atg-control-min-height)", css)
        self.assertIn("@media (max-width: 34rem)", css)

    def test_reorder_styles_cover_front_rows_and_back_evaluation(self):
        css = load_theme_stylesheet(
            "editorial",
            features=("reorder",),
            scope_class="atg-reorder-test",
        )
        for selector in (
            ".atg-v4-reorder__row.is-focused",
            ".atg-v4-reorder__value",
            ".atg-v4-reorder__handle",
            ".atg-v4-reorder__result-row.is-correct",
            ".atg-v4-reorder__result-row.is-incorrect",
            ".atg-v4-reorder__expected",
            ".atg-v4-reorder__result-row.is-focused",
        ):
            self.assertIn(selector, css)
        self.assertIn(".anki-component-card.atg-reorder-test .atg-v4-reorder", css)
        self.assertIn("min-height: 2.75rem", css)
        self.assertIn("@media (max-width: 34rem)", css)

    def test_cloze_styles_cover_native_states_and_randomized_output(self):
        css = load_theme_stylesheet(
            "editorial",
            features=("anki_cloze", "randomized_cloze"),
            scope_class="atg-cloze-test",
        )
        for selector in (
            ".anki-component-card--front .cloze",
            ".anki-component-card--back .cloze",
            ".atg-v4-random-cloze__output",
            ".atg-v4-random-cloze__fallback",
            '.atg-v4-random-cloze[data-atg-v4-error="true"]',
        ):
            self.assertIn(selector, css)
        self.assertIn(
            ".anki-component-card.atg-cloze-test.anki-component-card--front .cloze",
            css,
        )
        self.assertEqual(css.count("Component Mode v4 Cloze"), 1)
        self.assertIn("@media (max-width: 34rem)", css)

    def test_invalid_theme_feature_and_scope_are_rejected(self):
        with self.assertRaises(ThemeError):
            get_theme("../editorial")
        with self.assertRaises(ThemeError):
            load_theme_stylesheet("unknown")
        with self.assertRaises(ThemeError):
            load_theme_stylesheet("editorial", features=("unknown",))
        with self.assertRaises(ThemeError):
            load_theme_stylesheet("editorial", scope_class="../outside")
        with self.assertRaises(ThemeError):
            load_theme_stylesheet("editorial", features="answer")


if __name__ == "__main__":
    unittest.main()
