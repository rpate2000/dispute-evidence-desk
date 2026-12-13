-- End-of-day availability; never join a future evidence receipt.
WITH scoped AS (
  SELECT * FROM dispute
  WHERE received BETWEEN :as_of - :lookback + 1 AND :as_of
    AND deadline <= :as_of + :horizon AND cents >= :minimum
    AND (:reason IS NULL OR reason = :reason)
    AND (:channel IS NULL OR channel = :channel)
), readiness AS (
  SELECT s.*, req.kind AS kind, e.received AS evidence_received
  FROM scoped AS s
  JOIN requirement AS req ON req.reason = s.reason
  LEFT JOIN evidence AS e
    ON e.case_id = s.id AND e.kind = req.kind AND e.received <= :as_of
)
SELECT id, MIN(reason), MIN(channel), MIN(deadline), MIN(cents), MIN(review_minutes),
  CASE WHEN MIN(deadline) < :as_of THEN 'late'
       WHEN COUNT(evidence_received) < COUNT(*) THEN 'gap'
       ELSE 'ready' END AS status,
  GROUP_CONCAT(kind||':'||(evidence_received IS NOT NULL)) AS audit
FROM readiness
GROUP BY id
ORDER BY CASE WHEN :priority='value' THEN MIN(cents)*-1 ELSE MIN(deadline) END,
         CASE WHEN :priority='value' THEN MIN(deadline) ELSE MIN(cents)*-1 END,
         MIN(review_minutes), id;
