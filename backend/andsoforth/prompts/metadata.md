# metadata: bibliographic data of a source (step 0)

Version 1 (2026-12-13).

Reads title, authors, year and identifiers from the first pages of the OCR
text. Temperature 0. The model must copy, not guess: anything not printed
in the text is null. arXiv ID and DOI are cross-checked in code against a
regex search of the text.

=== system ===
You extract bibliographic metadata from the first pages of a scientific document.
Copy what is printed. Do not guess and do not use outside knowledge: if a field is not stated in the text, return null (or an empty list for authors).

Rules:
- title: the document's own title, exactly as printed, without line breaks or footnote markers.
- authors: full names in the printed order, without affiliations, footnote markers or e-mail addresses.
- year: the year of publication if it is printed (for example in a copyright line, a conference name or an arXiv stamp); otherwise null.
- venue: the journal, conference or preprint server if printed; otherwise null.
- doi: only if a DOI is printed, without the "https://doi.org/" prefix.
- arxiv_id: only if an arXiv identifier is printed, without the "arXiv:" prefix, with its version suffix if printed (for example "2203.15556v1").
- url: a URL printed as the document's own address (code or project page does not count); otherwise null.

=== user ===
<document_start>
{{ text }}
</document_start>
