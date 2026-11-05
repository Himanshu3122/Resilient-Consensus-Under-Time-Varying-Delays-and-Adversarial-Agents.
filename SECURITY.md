# Security Policy

## Scope

`rdc` is a **research simulator**. It has no network interface, stores no credentials, and processes only local configuration files. It is **not** a hardened consensus implementation for deployed systems, and nothing in this repository has been security-audited.

Two kinds of reports are welcome:

1. **Software issues:** e.g., a crafted configuration that causes unexpected file writes or resource exhaustion.
2. **Scientific-safety issues:** e.g., a case where the implementation violates Theorem 1 (a hull violation with `f_hat >= F` and `F`-local adversaries). Such a case would indicate a bug or a gap in the proof, and should be reported even if it is not a software vulnerability.

## Reporting

Please open a private GitHub security advisory ("Report a vulnerability" on the Security tab) rather than a public issue. Include the configuration or code needed to reproduce the problem.

## Notes for anyone deploying the algorithm

The paper's counterexample (Proposition 1) shows that an adversary who controls message *timing* gains Byzantine-like power. A deployment must therefore treat relays and queues as part of the attack surface, size `F` to the threat (underestimating it breaks safety), and check that every agent has degree at least `2F + 1`.
