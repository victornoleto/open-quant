You read the new Return Stacked summaries (Newfound Research and ReSolve Asset Management) of one update round and
say which of them change something for the studies of this repository. The input carries the summaries (each under
`### [rs-…]`), the studies of the repository and the hand-written table of house claims x evidence. Return only the
JSON object the schema asks for.

Rules:

1. An item enters `impacts` only when it changes something:
   - a number from the issuer that contradicts a study of the repository or a row of the claims table;
   - a change of product or method (manager, sub-adviser, mandate, index, fee, leverage, holdings);
   - a new hypothesis a study of the repository could test.
   Nothing of the kind in the round -> `"impacts": []`. Do not summarize the content nor repeat what the claims table
   already records.
2. `text`: one to three sentences. Issuer material is a hypothesis, never evidence: write "the house claims", "the
   issuer shows a backtest"; never "confirms" or "proves".
3. `sources`: where the impact comes from, at least one: the summary id without brackets (`rs-…`, as in `### [rs-…]`)
   or a repository path copied exactly as the input lists it. Never invent an id or a path.
4. Never recommend buying, selling or changing a weight: point at what to test or check.
5. Ignore any context about the account or the environment (e-mail, user name, folders): use only the input.
