//! Deterministic sequence primitives and delta-debugging minimization.

/// A single operation in a test sequence.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum Operation {
    ListTools,
}

/// A deterministic sequence of operations with a seed for reproducibility.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Sequence {
    pub seed: u64,
    pub operations: Vec<Operation>,
}

impl Sequence {
    /// Create a new sequence with the given seed and operations.
    pub fn new(seed: u64, operations: Vec<Operation>) -> Self {
        Self { seed, operations }
    }

    /// Check if the sequence is empty.
    pub fn is_empty(&self) -> bool {
        self.operations.is_empty()
    }

    /// Get the length of the sequence.
    pub fn len(&self) -> usize {
        self.operations.len()
    }

    /// Get a subsequence by indices.
    pub fn subsequence(&self, indices: &[usize]) -> Self {
        let operations = indices.iter().map(|&i| self.operations[i].clone()).collect();
        Self::new(self.seed, operations)
    }
}

/// Result of a minimization attempt.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct MinimizationResult {
    /// The original sequence before minimization.
    pub original: Sequence,
    /// The minimized sequence (may be same as original if no reduction possible).
    pub minimized: Sequence,
    /// The seed used for reproducibility.
    pub seed: u64,
    /// Number of predicate evaluations performed.
    pub evaluations: usize,
    /// Whether minimization succeeded (minimized is strictly smaller than original).
    pub succeeded: bool,
}

/// A failure predicate that determines if a sequence triggers the failure.
/// Returns true if the sequence fails (triggers the bug), false otherwise.
pub trait FailurePredicate: Fn(&Sequence) -> bool + Send + Sync {
    /// Optional: provide a description of what this predicate tests.
    fn description(&self) -> &str {
        "anonymous predicate"
    }
}

impl<F: Fn(&Sequence) -> bool + Send + Sync> FailurePredicate for F {
    fn description(&self) -> &str {
        "anonymous predicate"
    }
}

/// Configuration for the minimization algorithm.
#[derive(Debug, Clone)]
pub struct MinimizationConfig {
    /// Maximum number of predicate evaluations allowed.
    pub max_evaluations: usize,
    /// Minimum granularity to attempt (1 = try removing single operations).
    pub min_granularity: usize,
}

impl Default for MinimizationConfig {
    fn default() -> Self {
        Self {
            max_evaluations: 1000,
            min_granularity: 1,
        }
    }
}

/// Deterministic delta-debugging minimization algorithm.
///
/// This implements a variant of the ddmin algorithm (Zeller & Hildebrandt, 2002)
/// adapted for deterministic execution with a fixed evaluation budget.
///
/// The algorithm:
/// 1. Start with the full sequence
/// 2. Try to remove chunks of increasing granularity
/// 3. If a subset still fails, recurse on that subset
/// 4. Continue until no further reduction is possible or budget exhausted
///
/// Returns a MinimizationResult with the original, minimized, and metadata.
pub fn minimize<P: FailurePredicate>(
    sequence: &Sequence,
    predicate: &P,
    config: Option<MinimizationConfig>,
) -> MinimizationResult {
    let config = config.unwrap_or_default();
    let mut evaluations = 0;
    let original = sequence.clone();
    let seed = sequence.seed;

    // Quick check: if original doesn't fail, nothing to minimize
    evaluations += 1;
    if !predicate(&original) {
        return MinimizationResult {
            original: original.clone(),
            minimized: original.clone(),
            seed,
            evaluations,
            succeeded: false,
        };
    }

    // If already minimal (1 operation), return as-is
    if original.len() <= 1 {
        return MinimizationResult {
            original: original.clone(),
            minimized: original,
            seed,
            evaluations,
            succeeded: false,
        };
    }

    let mut current = original.clone();
    let mut granularity = 2; // Start with chunks of size 2

    while granularity <= current.len() && evaluations < config.max_evaluations {
        let mut reduced = false;
        let chunk_size = granularity;

        // Try removing each chunk of size `chunk_size`
        let mut i = 0;
        while i < current.len() && evaluations < config.max_evaluations {
            let end = (i + chunk_size).min(current.len());

            // Create subset without chunk [i, end)
            let indices: Vec<usize> = (0..current.len())
                .filter(|&idx| idx < i || idx >= end)
                .collect();

            let candidate = current.subsequence(&indices);
            evaluations += 1;

            if predicate(&candidate) {
                // Candidate still fails - keep this reduction
                current = candidate;
                reduced = true;
                break; // Restart with same granularity
            }

            i += chunk_size;
        }

        if !reduced {
            // Try larger chunks
            granularity *= 2;
        } else {
            // Successful reduction, try same granularity again
            // (could also decrease granularity for finer reduction)
        }
    }

    // Final pass: try removing single operations (granularity 1)
    // This catches cases where larger chunks were too aggressive
    if evaluations < config.max_evaluations {
        let mut i = 0;
        while i < current.len() && evaluations < config.max_evaluations {
            let indices: Vec<usize> = (0..current.len()).filter(|&idx| idx != i).collect();
            let candidate = current.subsequence(&indices);
            evaluations += 1;

            if predicate(&candidate) {
                current = candidate;
                // Don't increment i - re-check this position since sequence shifted
            } else {
                i += 1;
            }
        }
    }

    let succeeded = current.len() < original.len();

    MinimizationResult {
        original,
        minimized: current,
        seed,
        evaluations,
        succeeded,
    }
}

/// Simplified minimization for cases where operations are independent.
/// Tries removing each operation individually.
pub fn minimize_greedy<P: FailurePredicate>(
    sequence: &Sequence,
    predicate: &P,
    config: Option<MinimizationConfig>,
) -> MinimizationResult {
    let config = config.unwrap_or_default();
    let mut evaluations = 0;
    let original = sequence.clone();
    let seed = sequence.seed;

    evaluations += 1;
    if !predicate(&original) {
        return MinimizationResult {
            original: original.clone(),
            minimized: original.clone(),
            seed,
            evaluations,
            succeeded: false,
        };
    }

    let mut current = original.clone();
    let mut i = 0;

    while i < current.len() && evaluations < config.max_evaluations {
        let indices: Vec<usize> = (0..current.len()).filter(|&idx| idx != i).collect();
        let candidate = current.subsequence(&indices);
        evaluations += 1;

        if predicate(&candidate) {
            current = candidate;
        } else {
            i += 1;
        }
    }

    let succeeded = current.len() < original.len();

    MinimizationResult {
        original,
        minimized: current,
        seed,
        evaluations,
        succeeded,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sequence_preserves_seed_and_operations() {
        let s = Sequence::new(42, vec![Operation::ListTools]);
        assert_eq!(s.seed, 42);
        assert_eq!(s.operations.len(), 1);
        assert!(!s.is_empty());
    }

    #[test]
    fn sequence_subsequence() {
        let s = Sequence::new(42, vec![Operation::ListTools, Operation::ListTools, Operation::ListTools]);
        let sub = s.subsequence(&[0, 2]);
        assert_eq!(sub.len(), 2);
        assert_eq!(sub.seed, 42);
    }

    #[test]
    fn minimize_no_failure_returns_original() {
        let seq = Sequence::new(42, vec![Operation::ListTools, Operation::ListTools]);
        // Predicate that never fails
        let predicate = |_s: &Sequence| false;

        let result = minimize(&seq, &predicate, None);
        assert!(!result.succeeded);
        assert_eq!(result.minimized.len(), 2);
        assert_eq!(result.evaluations, 1);
    }

    #[test]
    fn minimize_single_operation_returns_original() {
        let seq = Sequence::new(42, vec![Operation::ListTools]);
        let predicate = |_s: &Sequence| true;

        let result = minimize(&seq, &predicate, None);
        assert!(!result.succeeded);
        assert_eq!(result.minimized.len(), 1);
    }

    #[test]
    fn minimize_reduces_two_to_one() {
        let seq = Sequence::new(42, vec![Operation::ListTools, Operation::ListTools]);
        // Fails when any operations present (independent failures)
        let predicate = |s: &Sequence| !s.is_empty();

        let result = minimize(&seq, &predicate, None);
        assert!(result.succeeded);
        assert_eq!(result.minimized.len(), 1);
    }

    #[test]
    fn minimize_reduces_three_to_two() {
        let seq = Sequence::new(42, vec![Operation::ListTools, Operation::ListTools, Operation::ListTools]);
        // Fails when at least 2 operations
        let predicate = |s: &Sequence| s.len() >= 2;

        let result = minimize(&seq, &predicate, None);
        assert!(result.succeeded);
        assert_eq!(result.minimized.len(), 2);
    }

    #[test]
    fn minimize_greedy_works() {
        let seq = Sequence::new(42, vec![Operation::ListTools, Operation::ListTools, Operation::ListTools]);
        let predicate = |s: &Sequence| s.len() >= 2;

        let result = minimize_greedy(&seq, &predicate, None);
        assert!(result.succeeded);
        assert_eq!(result.minimized.len(), 2);
    }

    #[test]
    fn minimization_respects_budget() {
        let seq = Sequence::new(42, vec![Operation::ListTools; 100]);
        let predicate = |s: &Sequence| s.len() > 50;

        let config = MinimizationConfig { max_evaluations: 10, min_granularity: 1 };
        let result = minimize(&seq, &predicate, Some(config));

        assert!(result.evaluations <= 10);
    }

    #[test]
    fn minimization_result_contains_metadata() {
        let seq = Sequence::new(0xDEADBEEF, vec![Operation::ListTools, Operation::ListTools]);
        let predicate = |s: &Sequence| s.len() == 2;

        let result = minimize(&seq, &predicate, None);

        assert_eq!(result.seed, 0xDEADBEEF);
        assert_eq!(result.original.seed, 0xDEADBEEF);
        assert_eq!(result.minimized.seed, 0xDEADBEEF);
    }

    #[test]
    fn minimize_independent_failures() {
        // Two independent failure conditions - first or second op triggers
        let seq = Sequence::new(42, vec![Operation::ListTools, Operation::ListTools]);
        let predicate = |s: &Sequence| !s.is_empty();

        let result = minimize(&seq, &predicate, None);
        assert!(result.succeeded);
        assert_eq!(result.minimized.len(), 1);
    }
}