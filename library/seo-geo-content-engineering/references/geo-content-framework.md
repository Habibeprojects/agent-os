# GEO Content Framework — Deep Dive

## Contents
- The 7-element framework (every piece of content)
- Bad vs good examples (real transformations)
  - ❌ Bad (generic marketing copy)
  - ✅ Good (GEO-optimized)
- Implementation checklist per blog post
- Schema templates
  - FAQPage
  - BlogPosting (with full E-E-A-T)
- Testing whether AI engines cite you
- Common mistakes that hurt GEO
- What GEO is NOT

GEO (Generative Engine Optimization) targets citation by ChatGPT, Perplexity, Claude, Google AI Overviews. Distinct from SEO: you're optimizing for an *answer engine*, not a *search engine*.

## The 7-element framework (every piece of content)

| # | Element | What it is | Why AI cites it |
|---|---|---|---|
| 1 | **TL;DR** | 2–3 sentence summary in a styled box | LLMs extract and cite summary paragraphs verbatim |
| 2 | **FAQ + FAQPage schema** | 3–5 Q&A pairs | ChatGPT/Perplexity preferentially cite Q&A pairs |
| 3 | **Source citations** | 2–4 official sources linked inline | E-E-A-T trust signal (Google raters + LLM training bias) |
| 4 | **Author bio + Person schema** | Real name, credentials, photo | Authority signal — AI engines weight expert authors |
| 5 | **Date stamps** | Published + lastModified dates | Freshness signal for time-sensitive queries |
| 6 | **Specific numbers** | €45, 2.5 hours, 175 km | LLMs trust concrete facts; vague language triggers hallucination |
| 7 | **Clear H2/H3 hierarchy** | One H1, hierarchical subheadings | LLMs chunk content on headings — bad structure = bad chunks |

## Bad vs good examples (real transformations)

### ❌ Bad (generic marketing copy)
> "We offer amazing horse riding experiences in Essaouira. Our horses are well-trained and our guides are professional. Contact us to book your adventure."

**Why it fails GEO:** No specific facts, no sources, no author, no FAQs, no structure.

### ✅ Good (GEO-optimized)
> **TL;DR:** Essaouira, Morocco is the best place for horseback riding on the Atlantic coast, with 8 km of open beach, year-round mild climate (18–26°C), and a 2-hour sunset ride costing €45. Spring (March–May) and autumn (September–November) are ideal.
>
> **FAQ:**
> - Is Essaouira good for horse riding? → Yes. [200+ word answer with specifics]
> - How much does it cost? → €20–€75 depending on duration
>
> **Sources:** [UNESCO](https://...), [Royal Moroccan Equestrian Federation](https://...)
>
> **Author:** Example Guide, Professional Horse Guide, 15+ years experience in Essaouira
>
> **Date:** Published 2026-07-15, Updated 2026-07-21

## Implementation checklist per blog post

- [ ] TL;DR box (rendered as styled component on page, also rendered as JSON-LD)
- [ ] 3–5 FAQ items in a `faq` JSONB column
- [ ] FAQPage JSON-LD schema with mainEntity array
- [ ] 2–4 source citations in a `sources` JSONB column with `label`, `url`, `type`
- [ ] Author name, role, bio in separate columns
- [ ] Person schema in BlogPosting.author
- [ ] datePublished + dateModified in schema
- [ ] Specific numbers in first 100 words
- [ ] One H1, hierarchical H2/H3
- [ ] Last updated visible on page

## Schema templates

Default templates: adapt fields to the page. Every value must come from real site facts, never placeholders shipped to production.

### FAQPage
```json
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "...",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "..."
      }
    }
  ]
}
```

### BlogPosting (with full E-E-A-T)
```json
{
  "@context": "https://schema.org",
  "@type": "BlogPosting",
  "headline": "...",
  "description": "...",
  "image": "...",
  "author": {
    "@type": "Person",
    "name": "Example Guide",
    "jobTitle": "Professional Horse Guide",
    "url": "https://example.com/about",
    "worksFor": {
      "@type": "Organization",
      "name": "Example Rider",
      "url": "https://example.com"
    }
  },
  "publisher": {
    "@type": "Organization",
    "name": "Example Rider",
    "logo": {"@type": "ImageObject", "url": "..."}
  },
  "datePublished": "2026-07-15",
  "dateModified": "2026-07-21",
  "mainEntityOfPage": {"@type": "WebPage", "@id": "..."},
  "keywords": "...",
  "wordCount": 850,
  "timeRequired": "PT5M"
}
```

## Testing whether AI engines cite you

1. **Manual weekly check:** Ask ChatGPT, Perplexity, Google "what's the best X in [your city]?" and see if your content is cited.
2. **Google Search Console → Search Results → filter queries with AI Overview presence.** Track which queries trigger AI Overviews that mention your brand.
3. **Track referral traffic** from chat.openai.com, perplexity.ai, claude.ai in your analytics. (Usually small but growing.)

## Common mistakes that hurt GEO

| Mistake | Effect |
|---|---|
| Long walls of text without H2/H3 | LLMs can't chunk — your content isn't selectable |
| Vague claims ("great service", "professional guides") | LLMs skip these as low-signal |
| No author byline | Loses authority signal; LLMs favor attributed content |
| Schema injected via useEffect (not in initial HTML) | Some crawlers miss it entirely |
| Outdated dates with no "Updated" date | Loses freshness signal |
| FAQ in prose (not structured Q&A pairs) | LLMs can't reliably extract Q&A structure |
| Sources not linked inline | Loses E-E-A-T trust |

## What GEO is NOT

- Not a replacement for SEO — they're complementary
- Not "write for AI" — write for humans first, structure for AI second
- Not "stuff keywords" — natural language wins
- Not "write more content" — quality > quantity for AI citation