"""Version of the email-to-application association policy.

Lives in ``core`` so the database can stamp manual confirmations without importing ``integrations``.
``integrations.email_associate`` re-exports it (old import path stays valid).
"""

# Bump when evidence weights, thresholds, or ambiguity margin change.
# 1.1.0: employer domain + company + title on the same case combine (T01.10 M1/M2).
ASSOCIATION_POLICY_VERSION = "1.1.0"
