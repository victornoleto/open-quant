"""Return Stacked source: the two websites (returnstackedetfs.com, returnstacked.com), the PDFs they link, the
webinar landing pages and the @ReturnStacked YouTube channel.

Issuer material: the backtests are hypothetical and the text is marketing. Summaries carry it as hypotheses to test,
never as evidence. Raw and extracted files live in brain/private/returnstacked/ (copyright, size); the versioned
layers live in brain/sources/returnstacked/."""
from pathlib import Path

PRIVATE = Path("brain/private/returnstacked")      # relative to the repository root
SOURCE = Path("brain/sources/returnstacked")
PRODUCTS = ("RSST", "RSSY", "RSBT", "RSBY", "RSSB", "RSSX", "RSIT", "RSBA")
