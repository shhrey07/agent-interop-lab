//! Deterministic sequence primitives; generation and shrinking are future milestones.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Operation { ListTools }
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Sequence { pub seed: u64, pub operations: Vec<Operation> }
impl Sequence {
    pub fn new(seed: u64, operations: Vec<Operation>) -> Self { Self { seed, operations } }
    pub fn is_empty(&self) -> bool { self.operations.is_empty() }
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
}
