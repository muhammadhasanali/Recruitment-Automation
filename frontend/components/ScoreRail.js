// The score as a rail with two ticks (review line and assessment line), so HR sees
// at a glance how close a candidate is to the cut-off, not just a number.
export default function ScoreRail({ score, review = 60, assess = 80 }) {
  const tone = score >= assess ? "good" : score >= review ? "mid" : "low";
  return (
    <div className="rail-wrap" title={`Match score ${score}%`}>
      <span className={`rail-num ${tone}`}>{score}%</span>
      <div className="rail" role="img" aria-label={`Match score ${score} percent`}>
        <div className={`rail-fill ${tone}`} style={{ width: `${score}%` }} />
        <i className="tick" style={{ left: `${review}%` }} />
        <i className="tick" style={{ left: `${assess}%` }} />
      </div>
    </div>
  );
}
