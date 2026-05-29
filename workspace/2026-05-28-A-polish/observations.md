

1. The formula is not parsed into Latex code / more formated syntax. The current parsed texts from pymupdf is bunch of text or even errors. Example: on page 474, the article-325f, paragaph 7, there is a formula whose parsed content is completly non-sense. Could we try if we could rely on LLM or `Markitdown` package to improve the parsing quality of the PDF content? 

2. The application design needs improvements:
    - The block header show full path: instead of a simple "PARAGRAPH", and a number below, show the full path to this node. The current header is simply a number / label when collapsed, with this new header, the user could see more clearly on what we have here.
    - The outgoing / incoming link also has the similar issue. I noticed that the inline reference detection could work but the resolval of the target is not clear. For example, in article 325g, paragraph 3, there is reference to "paragraph 2", which is quite clear in this content that it refers to the previous paragraph under the same article. However, the resolved outgoing references mark it as "ambiguous" and linked to paragraph 2 of article 2, the first appearance of paragraph 2 in the whole document. We need to improve the reference resolution logic to make it more context-aware, so that it can correctly identify the intended target based on the surrounding content.
    
3. The code-based deterministic could be used for more validation if haven't done yet. To list a few examples:
    - Check if the node name in the parsed content are correct. For example, we have the child node / parent node in the parsed JSONL content, we could validate if those values are correct.
    