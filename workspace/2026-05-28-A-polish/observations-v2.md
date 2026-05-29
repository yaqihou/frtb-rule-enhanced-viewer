

## 1. Interactive viewer

1. The new sytle `PART THREE > TITLE IV > CHAPTER 1 > Article 325f > 7.` need update 
2. Let's prepare two versions of the viewer, one dev version including the information we have so far, like the debug details as below:

    ```text
    same_article 0.97: PART THREE > TITLE IV > CHAPTER 1 > Article 325g > 2.
    global_number_match 0.55: PART THREE > TITLE I > CHAPTER 3 > Article 102 > 2.
    global_number_match 0.55: PART THREE > TITLE I > CHAPTER 3 > Article 103 > 2.
    global_number_match 0.55: PART THREE > TITLE I > CHAPTER 3 > Article 104 > 2.
    global_number_match 0.55: PART THREE > TITLE I > CHAPTER 3 > Article 104a > 2.
    ```

    Then, a production version, which DOES NOT show the outgoing references as separate block, but instead, conver the inline text into a hyper link so that the user could click on it to go to the target node directly. For the incoming references, we still need to maintain it as a separate block below the main content (and hide it if no incoming references, the current dev version will show a none while still keep the block as placeholder). The production version should be more user friendly and clean, while the dev version is more for debugging and development purposes.
    
    **This production version means in the parsed JSON/JSONL data, we want to add the location of outgoing references text inline, if we haven't done it already**. One example is like: the original text is saved as "Article 1 shows ....", then we will maintain a separate field to store the location of the outgoing reference text, like "Article 1" is at offset 0-9 in the original text; and maybe also the outgoing reference target. Then, when we render the content in the viewer, we will know that text should be converted into a hyper link to the target node. This way, we could maintain the original text as is, while still providing a user friendly way to navigate to the target node.

3. The content is not respecting the good structure. For example, in `PART THREE > TITLE II > CHAPTER 6 > SECTION 9 > Article 300`, the . Similarly, the Article 301 

4. The outgoing reference parsing contains "self-reference" issue. For example, the content of `PART THREE > TITLE II > CHAPTER 5 > Article 248` is just "Article 248 Exposure Value", and the current parsed results treate "Article 248" as an outgoing reference to itself, which is not correct. We need to improve the parsing logic to avoid such self-reference issue. One possible solution is to check if the outgoing reference target is the same as the current node, and if so, we should ignore it and not treat it as an outgoing reference.

5. The incoming reference: 

6. Footnote marker: 

## 2. Other Parsing Issue

1. The discontinuous text issue, for example, in `article-243 paragraph-1` , the two point a and b are inserted "half way" in the middle of the paragraph, and we then have few more content after point b. Those content below to paragraph-1 but NOT belong to point b. The current parsing logic will treat all the content after point b as part of point b, which is not correct.

    This may be a minor issue and won't affect reading, but this imposes a challenge on our design, i.e. how to design / handgle such discontinuous text issue in the parsed JSON/JSONL data. One possible solution is to ALWAYS ensure a linear order in our parsed nodes, that means the main content of article 243 paragraph will have 4 parts: the content of paragraph-1 before point a, the content of point a, the content of point b, and the content of paragraph-1 after point b. The order of those 4 parts will be maintained in the parsed data, and we will have a "parent_id" field to indicate that all those 4 parts belong to the same parent node, i.e. article-243 paragraph-1.
    
2. The clean text stripped the paragraph break as well. As shown in the json data below, the clean text is indeed clean, but we also lost the paragraph break, making the final content less readable. We may need to improve the clean text generation logic to keep the paragraph break, or we could have a separate field to store the original text with paragraph break, so that we could use it for rendering in the viewer.

    ```json
    {
        "child_ids": [],
        "confidence": 0.9,
        "correlations": [],
        "entities": [],
        "heading": null,
        "id": "eu:575-2013:2026-06-26:article-243:paragraph-1:point-b",
        "issues": [],
        "label": "(b)",
        "number": "b",
        "order": 2604,
        "parent_id": "eu:575-2013:2026-06-26:article-243:paragraph-1",
        "path": [
            "eu:575-2013:2026-06-26",
            "eu:575-2013:2026-06-26:part-three",
            "eu:575-2013:2026-06-26:title-2:n-3",
            "eu:575-2013:2026-06-26:chapter-5:n-2",
            "eu:575-2013:2026-06-26:article-243",
            "eu:575-2013:2026-06-26:article-243:paragraph-1"
        ],
        "references": [
            "ref-0002643",
            "ref-0002644",
            "ref-0002645",
            "ref-0002646",
            "ref-0002647",
            "ref-0002648"
        ],
        "source": {
            "extraction_method": "pymupdf_text_rules",
            "page_spans": [
                {
                    "bbox": null,
                    "block_ids": [
                        "p0338-b0003"
                    ],
                    "char_end": null,
                    "char_start": null,
                    "page_number": 338
                },
                {
                    "bbox": null,
                    "block_ids": [
                        "p0338-b0004"
                    ],
                    "char_end": null,
                    "char_start": null,
                    "page_number": 338
                },
                {
                    "bbox": null,
                    "block_ids": [
                        "p0338-b0005"
                    ],
                    "char_end": null,
                    "char_start": null,
                    "page_number": 338
                },
                {
                    "bbox": null,
                    "block_ids": [
                        "p0338-b0006"
                    ],
                    "char_end": null,
                    "char_start": null,
                    "page_number": 338
                }
            ],
            "pages": [
                338
            ],
            "source_markdown": [
                "output/pages/page-0338.md"
            ],
            "source_page_json": [
                "output/pages/page-0338.json"
            ]
        },
        "text_clean": "the aggregate exposure value of all exposures to a single obligor at ABCP programme level does not exceed 3 % of the aggregate exposure value of all exposures within the ABCP programme at the time the exposures were added to the ABCP programme. For the purposes of this calculation, loans or leases to a group of connected clients, to the best knowledge of the sponsor, shall be considered as exposures to a single obligor. In the case of trade receivables, point (b) of the first subparagraph shall not apply where the credit risk of those trade receivables is fully covered by eligible credit protection in accordance with Chapter 4, provided that in that case the protection provider is an institution, an investment firm, an insurance undertaking or a reinsurance undertaking. In the case of securitised residual leasing values, point (b) of the first subparagraph shall not apply where those values are not exposed to refinancing or resell risk due to a legally enforceable commitment to repurchase or refinance the exposure at a pre-determined amount by a third party eligible under Article 201(1). By way of derogation from point (a) of the first subparagraph, where an institution applies Article 248(3) or has been granted permission to apply the Internal Assessment Approach in accordance with Article 265, the risk weight that institution would assign to a liquidity facility that completely covers the ABCP issued under the programme is equal to or smaller than 100 %.",
        "text_original": "the aggregate exposure value of all exposures to a single obligor at ABCP programme level does not exceed 2 % of the aggregate exposure value of all exposures within the ABCP programme at the time the exposures were added to the ABCP programme. For the purposes of this calculation, loans or leases to a group of connected clients, to the best knowledge of the sponsor, shall be considered as exposures to a single obligor.\n▼M9\nIn the case of trade receivables, point (b) of the first subparagraph shall\nnot apply where the credit risk of those trade receivables is fully\ncovered by eligible credit protection in accordance with Chapter 4,\nprovided that in that case the protection provider is an institution, an\ninvestment firm, an insurance undertaking or a reinsurance undertaking.\n▼M5\nIn the case of securitised residual leasing values, point (b) of the first\nsubparagraph shall not apply where those values are not exposed to\nrefinancing or resell risk due to a legally enforceable commitment to\nrepurchase or refinance the exposure at a pre-determined amount by a\nthird party eligible under Article 201(1).\nBy way of derogation from point (a) of the first subparagraph, where\nan institution applies Article 248(3) or has been granted permission to\napply the Internal Assessment Approach in accordance with Article 265,\nthe risk weight that institution would assign to a liquidity facility that\ncompletely covers the ABCP issued under the programme is equal to or\nsmaller than 100 %.",
        "type": "point"
    }
    ```

2. Header / Footer Parsing: the document have the header with text like `02013R0575 — EN — 26.06.2026 — 021.001 — 338`, where 338 is the page number. Sometimes, those contents will be added in the parsed data. For example, see "PART THREE > TITLE II > CHAPTER 5 > Article 243 > 1.".

## 3. LLM Enrichment Design

It is a good way in current implementation that we have the code-based extraction as "base copy" and then we have the LLM enrichment as "enriched overrides" to be merged together.  That means we could maintain each part independently and drop in new enrichments on demand.

A few items to check:

1. Whether such LLM enrichment is extended for table as well
2. How to perform the LLM enrichment automatically for the whole document, instead of manually for each item revieweed. The proposed design is that:
    1. In the pass 1 to get the base copy, we could also generate a list of *candidate* items that need LLM enrichment
    2. and then in the pass 2, we could feed those items to LLM to get the enriched copy. This step could be done in batch if we turn to a code-base LLM calling orchestration, or in current proposal, we will call subagents in the agent harness to process all those items in batches.


The current override may need to be improved as well:

- Issue: current override is to prepend the enrichment as a separate block, while the original base content is below without change anything.
- Proposed solution: we should leverage LLM to do such enrichment by **merging** the enriched copy with the base copy with LLM. Yet, we still want to mark it as "potential incorrect" to alert the user that this part is NOT directly from original text, but from an AI enhanced process.
- Impact: with the proposed solution, the end user will see a natural and clean content directly, while still have enough information to tell which part is from original text and which part is from LLM enrichment. The user could also click on the "potential incorrect" mark (or a separate text like "[show original]") to see the original base copy for comparison.
