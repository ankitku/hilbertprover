# HILBERT: Formal proof building replication

**Author: Ankit Kumar**

A near-replication of the HILBERT algorithm from the paper ["HILBERT: Recursively Building Formal Proofs with Informal Reasoning"](https://arxiv.org/abs/2509.22819) with a novel **human-in-the-loop interactive approach** that replaces locally running LLMs or API calls with human-mediated LLM interactions.

**Original Paper Approach**

```
System → API Call → LLM → Response → System
         (automated, ~1-5 seconds)
```

**This Implementation:**

```
System → Display Prompt → Human → Copy to LLM → Get Response →
Human → Paste Response → System
         (manual, ~30-60 seconds per interaction)
```

This approach trades automation for flexibility and transparency.

## About this Project

The official artifacts associated with the paper are unavailable at this time. Hence this project is an attempt to implement the HILBERT algorithm described in the paper from scratch, with the help of Claude 4.5. When trying to do so, I faced the following issues:

- **High Resource Requirements** Running DeepSeek-Prover-V2-7B, one of the LLMs required for reasoning and producing Lean proofs, would take prohibitively long time to run locally on my Mac M1. I waited 10 mins for a single query before having to kill it.
- **Costly API calls** My plan was to make use of Amazon Bedrock to make calls to backend LLMs. However, I wanted to make sure that the code works before incurring costs.

So, I decided to implement the core HILBERT algorithm with a key architectural difference: instead of making direct API calls to LLMs or running them locally, this project adopts an **interactive workflow** where prompts are displayed to users who manually interact with any LLM of their choice. This design decision enables:

- **Quick and Easy Testing of the core Algorithm**

- **Pluggable**: I tested with different combinations of informal and formal proof LLMs, including ChatGPT 5 for informal proofs, and Claude 4.5 for formal proofs. The project can now be extended with calls to LLM APIs or locally running LLMs.
- **Educational clarity**: Full visibility into every prompt and response, and clear understanding of how HILBERT guides theorem proving
- **Model flexibility**: Test with any LLM (Claude, ChatGPT, GPT-4, Gemini, etc.)
- **Zero API costs**: No subscription or API key requirements
- **Comparative analysis**: Easy comparison between different models

## 🔍 Comparison to Original HILBERT Paper

### Similarities (Core Algorithm Preserved)

✅ **Recursive decomposition strategy**: Complex theorems broken into simpler subgoals  
✅ **Three-tier approach**: Direct proof → Informal reasoning → Decomposition  
✅ **Formal verification**: All proofs verified with Lean 4  
✅ **Hybrid reasoning**: Combines informal mathematical intuition with formal tactics  
✅ **Depth-limited recursion**: Prevents infinite decomposition loops

### Key Differences (Implementation Choices)

| Aspect                | Original Paper               | This Implementation                     |
| --------------------- | ---------------------------- | --------------------------------------- |
| **LLM Integration**   | Automated API calls          | Manual copy-paste workflow              |
| **Cost Model**        | Per-token API charges        | Zero cost (use any free/paid LLM)       |
| **Latency**           | Automated, ~seconds          | Human-mediated, ~30-60s per interaction |
| **Model Lock-in**     | Tied to specific API         | Any LLM can be used                     |
| **Theorem Retrieval** | Semantic search over Mathlib | Not implemented (simplified)            |
| **Refinement Loop**   | Automated error correction   | Single attempt per strategy             |
| **Parallelization**   | Concurrent subgoal proving   | Sequential proving                      |

### Simplifications Made

This replication of HILBERT omits:

- **Theorem retrieval system**: No semantic search over Mathlib theorems
- **Error-based refinement**: Does not iterate on compiler errors with LLM
- **Caching layer**: No proof attempt memoization
- **Parallel execution**: Subgoals proven sequentially
- **Production optimizations**: Timeout handling, retry logic, etc.

These simplifications focus the implementation on demonstrating the **core recursive decomposition algorithm** while maintaining the essential hybrid reasoning approach.

## The Core HILBERT Algorithm

HILBERT uses a tiered recursive approach:

```
1. TRY: Generate Lean tactics directly
   ├─ Success? → Return proof
   └─ Fail → Continue to step 2

2. TRY: Generate informal reasoning, then guided tactics
   ├─ Success? → Return proof
   └─ Fail → Continue to step 3

3. DECOMPOSE: Break goal into 2-4 subgoals
   ├─ For each subgoal: Recursively apply steps 1-3
   ├─ All succeed? → Combine subproofs
   └─ Any fail? → Return failure
```

## 🧪 Findings & Challenges

### Key Observations

#### 1. **Proof Combination is Hard**

When HILBERT successfully proves subgoals independently, combining them into a valid parent proof often fails. Example from our testing:

**Subgoal 1** (Base case): `∀ m : ℕ, 0 + Nat.succ m = Nat.succ (0 + m)` ✓  
**Subgoal 2** (Inductive step): `∀ k m : ℕ, ... → ...` ✓  
**Combined proof**: ❌ LLM introduced errors in variable bindings

Another example is shown in [F2FTrace.txt](F2FTrace.txt). where the final proof combination step fails. The core issue is that LLMs lack understanding of how proof context transforms during case analysis. E.g. after

```Lean
obtain ⟨k, rfl⟩ := Int.even_or_odd a
```

the goal becomes (k + k) ^ 2 rather than (2 \* k) ^ 2, breaking calc steps that worked in isolation. This suggests that successful automated theorem proving requires not just tactic generation, but deep understanding of proof state evolution. The paper has a Assembly Correction agent (listed in Appendix, page 24) exactly for this purpose, to identify and correct errors in proof assembly.

This also highlights the semantic gap between understanding mathematical reasoning (which LLMs do well) and manipulating formal proof states (which requires precise understanding of proof assistant mechanics).

#### 2. **Direct Tactics Often Suffice**

Many theorems that seem complex can be solved with powerful tactics like `omega`, `ring`, or `simp`. The recursive decomposition is most valuable when:

- Direct tactics timeout or fail
- The theorem requires domain-specific reasoning
- Novel proof strategies are needed

#### 3. Tactic Brittleness & Context Sensitivity

- omega sometimes works standalone but fails in specific contexts, especially with modular arithmetic.
- ring can fail if expressions are not in expected normal forms
- the prover needs to try alternatives or have deeper understanding of when tactics apply. In this project, I gained some amount of understanding and was able to select alternative proofs that worked over those which didn't (like omega for modular arithmetic).

#### 4. **LLM Variability**

Different LLMs show varying strengths:

- **Claude Sonnet 4.5**: Excellent at generating formal Lean proofs, given informal proof text.
- **ChatGPT-5**: Excellent at informal proofs. Did not use strong tactics like ring or omega like Claude did for formal proofs.

#### 5. **Prompt Engineering Matters**

Small changes to prompts impact success rates:

- Explicitly stating "provide ONLY tactics" reduces formatting errors
- Including common tactic lists helps guide responses
- Examples in prompts improve structural correctness

### Known Limitations

1. **No theorem retrieval**: Cannot leverage existing Mathlib lemmas beyond what LLMs know
2. **No error refinement**: Single attempt per strategy, no iterative correction
3. **Manual latency**: Human copy-paste adds 30-60s per interaction
4. **Limited depth**: Max recursion depth prevents solving very complex theorems
5. **Sequential execution**: Subgoals proven one at a time, not in parallel

## 📋 Requirements

- **Python 3.8+**
- **Lean 4** with Mathlib library
- **Lake** (Lean build tool)
- Access to any modern LLM (Claude, ChatGPT, GPT-4, etc.)

## 🚀 Installation & Setup

### 1. Install Lean 4

```bash
curl https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -sSf | sh
source ~/.profile
```

### 2. Clone and Setup Project

```bash
git clone https://github.com/ankitku/hilbertprover.git
cd hilbertprover
```

### 3. Build Lean Project

```bash
cd lean_project
lake update
lake build  # Takes 10-30 minutes first time
cd ..
```

### 4. Verify Setup

```bash
python3 hilbert.py
```

## 🎮 Usage

### Quick Start

```bash
python3 hilbert.py
```

### Available Theorems

```
📚  AVAILABLE THEOREMS
======================================================================
[1] Addition with zero (Easy)
    Theorem: ∀ n : ℕ, n + 0 = n

[2] Commutativity of addition (Medium)
    Theorem: ∀ n m : ℕ, n + m = m + n

[3] Associativity of addition (Medium)
    Theorem: ∀ a b c : ℕ, (a + b) + c = a + (b + c)

[4] Multiplication with zero (Easy)
    Theorem: ∀ n : ℕ, n * 0 = 0

[5] Distributivity (Hard)
    Theorem: ∀ a b c : ℕ, a * (b + c) = a * b + a * c

[6] Double negation (Hard)
    Theorem: ∀ p : Prop, ¬¬p → p

[7] Successor addition (Medium)
    Theorem: ∀ n m : ℕ, n + Nat.succ m = Nat.succ (n + m)

[0] Enter custom theorem
======================================================================
```

### Example Session

**Step 1:** Select theorem

```
Select a theorem (or 'q' to quit): 2
✓ Selected: Commutativity of addition
```

**Step 2:** System shows prompt

```
======================================================================
📋  PROOF GENERATION
======================================================================
You are a Lean 4 theorem prover. Generate tactics to prove this goal.

GOAL: ∀ n m : ℕ, n + m = m + n
...
======================================================================
```

**Step 3:** Copy to LLM, get response, paste back

```
👇 Paste the response below (Enter twice when done):

intro n m
ring

[Press Enter twice]
```

**Step 4:** View results

```
✓ Direct proof works

📊  FINAL RESULT
======================================================================
✅ PROOF SUCCESSFUL!

🌳  COMPLETE PROOF TREE
======================================================================
Goal: ∀ n m : ℕ, n + m = m + n
  Proof: intro n m
         ring

theorem example : ∀ n m : ℕ, n + m = m + n := by
  intro n m
  ring

### Custom Theorems
📝  FINAL LEAN PROOF
theorem example : ∀ n m : ℕ, n + m = m + n := by
  intro n m
  ring

### Custom Theorems
======================================================================
theorem example : ∀ n m : ℕ, n + m = m + n := by
  intro n m
  ring
```

### Example F2F Run

For a complete trace of proving a theorem from the miniF2F dataset, see [F2FTrace.txt](F2FTrace.txt).

### Custom Theorems

Choose option `[0]` to prove your own theorem:

```
Enter your theorem: ∀ n m : ℕ, n ≤ m ∨ m ≤ n
```

## 🏗️ Architecture

### Core Components

```python
class LeanVerifier:
    """Verifies proofs by compiling Lean 4 code"""
    - Creates temporary .lean files
    - Runs lake/lean compiler
    - Parses success/error output

class LLM:
    """Manages interactive prompt/response workflow"""
    - Formats prompts for display
    - Collects multi-line user input
    - Parses LLM responses

class Hilbert:
    """Implements recursive proving algorithm"""
    - prove(): Main entry point
    - _recursive_prove(): Three-tier strategy
    - _combine_proofs(): Merges subgoal proofs

class ProofNode:
    """Represents proof tree structure"""
    - Tracks goals, proofs, subgoals
    - Renders complete proof trees
```

### Proof Tree Structure

```
Goal: ∀ n m : ℕ, n + m = m + n
├─ Strategy 1: Direct proof → Failed
├─ Strategy 2: Informal + guided → Failed
└─ Strategy 3: Decomposition
   ├─ Subgoal 1: ∀ m : ℕ, 0 + m = m + 0
   │  └─ Direct proof → Success ✓
   └─ Subgoal 2: ∀ k m : ℕ, (k + m = m + k) → ...
      └─ Direct proof → Success ✓
   └─ Combine proofs → Success ✓
```

## 📁 Project Structure

```
hilbert/
├── hilbert.py          # Main theorem prover (450 lines)
├── README.md           # This file
├── .gitignore
└── lean_project/       # Lean 4 verification
    ├── Main.lean
    ├── Hilbert.lean
    ├── lakefile.lean
    ├── lean-toolchain
    └── .gitignore
```

## 📚 References

- [HILBERT Paper](https://arxiv.org/abs/2509.22819): Original algorithm description
- [Lean 4 Documentation](https://lean-lang.org/): Formal verification language
- [Mathlib](https://github.com/leanprover-community/mathlib4): Mathematics library for Lean
- [miniF2F](https://github.com/openai/miniF2F): Formal mathematics benchmark

## 📄 License

This project is open source under the MIT License.

## 🙏 Acknowledgments

- Apple Research for the HILBERT paper and algorithm
- Lean 4 and Mathlib community for the formal verification foundation
- Anthropic, OpenAI for making advanced LLMs accessible
- The automated theorem proving research community

---

**Note**: This is an educational replication focused on demonstrating the core HILBERT algorithm. For production theorem proving, consider the original paper's full implementation with automated API calls, theorem retrieval, and error refinement.

**Ready to explore?** Run `python3 hilbert.py` and experience recursive theorem proving with modern LLMs!
