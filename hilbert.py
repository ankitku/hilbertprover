"""
Minimal HILBERT implementation - Interactive mode with examples
"""
import subprocess
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Goal:
    statement: str
    depth: int = 0


@dataclass
class ProofNode:
    """Represents a node in the proof tree"""
    goal: str
    proof: Optional[str] = None
    subgoals: List['ProofNode'] = None
    informal: Optional[str] = None
    depth: int = 0
    
    def __post_init__(self):
        if self.subgoals is None:
            self.subgoals = []
    
    def to_string(self, indent: int = 0) -> str:
        """Convert proof tree to readable string"""
        lines = []
        prefix = "  " * indent
        
        # Show goal
        lines.append(f"{prefix}Goal: {self.goal}")
        
        # Show informal reasoning if available
        if self.informal:
            lines.append(f"{prefix}  Informal: {self.informal[:100]}...")
        
        # Show proof or subgoals
        if self.proof:
            lines.append(f"{prefix}  Proof: {self.proof}")
        elif self.subgoals:
            lines.append(f"{prefix}  Decomposed into {len(self.subgoals)} subgoals:")
            for i, sg in enumerate(self.subgoals, 1):
                lines.append(f"{prefix}  --- Subgoal {i} ---")
                lines.append(sg.to_string(indent + 2))
        
        return "\n".join(lines)


class LeanVerifier:
    """Verifies Lean 4 proofs"""
    def __init__(self, project_path: str = "./lean_project"):
        self.project_path = Path(project_path)
        if not self.project_path.exists():
            print(f"⚠️  Warning: {self.project_path} does not exist!")
            print(f"    Current directory: {Path.cwd()}")
            print(f"    Creating directory...")
            self.project_path.mkdir(parents=True, exist_ok=True)
    
    def verify(self, theorem: str, proof: str) -> tuple[bool, str]:
        """Returns (success, error_message)"""
        # Ensure all proof lines are properly indented
        proof_lines = proof.strip().split('\n')
        indented_proof = '\n  '.join(proof_lines)
        
        lean_code = f"""import Mathlib

theorem auto_theorem : {theorem} := by
  {indented_proof}
"""
        print(f"\n🔍 Verifying Lean code:")
        print(f"{'─'*60}")
        print(lean_code)
        print(f"{'─'*60}\n")
        
        temp_file = self.project_path / "Temp.lean"
        temp_file.write_text(lean_code)
        
        try:
            print("⏳ Running Lean verification (may take up to 60 seconds)...")
            result = subprocess.run(
                ["lake", "env", "lean", "Temp.lean"],  # Use relative path
                cwd=self.project_path,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                print("✓ Lean verification SUCCESS\n")
            else:
                print("✗ Lean verification FAILED\n")
                
                # Check for common issues
                output = result.stderr + result.stdout
                if "unknown module prefix 'Mathlib'" in output:
                    print("⚠️  ERROR: Mathlib is not installed!")
                    print("    Run these commands in lean_project/:")
                    print("    1. lake update")
                    print("    2. lake build  (takes 10-30 minutes)\n")
                elif result.stderr:
                    print(f"STDERR:\n{result.stderr[:500]}\n")
                elif result.stdout:
                    print(f"STDOUT:\n{result.stdout[:500]}\n")
                if not result.stderr and not result.stdout:
                    print("No output from Lean (both stdout and stderr are empty)\n")
            
            return (result.returncode == 0, result.stderr)
        except Exception as e:
            print(f"✗ Exception: {e}\n")
            return (False, str(e))
        finally:
            temp_file.unlink(missing_ok=True)


class LLM:
    """Interactive LLM - paste prompts manually"""
    
    def informal_proof(self, goal: str) -> str:
        """Generate informal proof strategy"""
        prompt = f"""You are a mathematical reasoning expert. Provide a clear, step-by-step informal proof strategy.

GOAL: {goal}

Provide an informal proof strategy in 2-4 sentences. Focus on the key steps and reasoning."""
        
        return self._interactive_prompt("INFORMAL PROOF", prompt)
    
    def decompose(self, goal: str, informal: str) -> List[str]:
        """Break goal into subgoals"""
        prompt = f"""You are decomposing a proof goal into smaller subgoals.

MAIN GOAL: {goal}

INFORMAL STRATEGY: {informal}

Break this into 2-4 concrete subgoals. Each should be:
- More specific than the main goal
- Independently provable
- Together sufficient to prove the main goal

Format your response EXACTLY as:
SUBGOAL 1: <statement>
SUBGOAL 2: <statement>
...

Use proper Lean 4 syntax for statements (e.g., ∀ n : ℕ, ...)"""
        
        response = self._interactive_prompt("DECOMPOSITION", prompt)
        return self._parse_subgoals(response)
    
    def generate_proof(self, goal: str, informal: str = "") -> str:
        """Generate Lean tactics"""
        hint = f"\nINFORMAL HINT: {informal}" if informal else ""
        
        prompt = f"""You are a Lean 4 theorem prover. Generate tactics to prove this goal.

GOAL: {goal}{hint}

Provide ONLY the Lean 4 tactics (what goes after 'by'), NOT the full theorem statement.
Common tactics: rfl, ring, simp, intro, apply, exact, omega, norm_num

Your response should be valid Lean 4 tactics only."""
        
        return self._interactive_prompt("PROOF GENERATION", prompt)
    
    def _interactive_prompt(self, title: str, prompt: str) -> str:
        """Display prompt and get user's LLM response"""
        print("\n" + "="*70)
        print(f"📋  {title}")
        print("="*70)
        print(prompt)
        print("="*70)
        print("\n👆 Copy the above prompt to your LLM")
        print("👇 Paste the response below (Enter twice when done):\n")
        
        lines = []
        empty_count = 0
        while True:
            line = input()
            if line == "":
                empty_count += 1
                if empty_count >= 2:
                    break
            else:
                empty_count = 0
                lines.append(line)
        
        response = '\n'.join(lines).strip()
        print(f"\n✓ Got response ({len(response)} chars)\n")
        return response
    
    def _parse_subgoals(self, response: str) -> List[str]:
        """Extract subgoals from LLM response"""
        subgoals = []
        for line in response.split('\n'):
            line = line.strip()
            if line.startswith('SUBGOAL'):
                parts = line.split(':', 1)
                if len(parts) == 2:
                    subgoals.append(parts[1].strip())
        return subgoals


class Hilbert:
    """Recursive theorem prover"""
    def __init__(self, max_depth: int = 3):
        self.verifier = LeanVerifier()
        self.llm = LLM()
        self.max_depth = max_depth
    
    def prove(self, goal_str: str, depth: int = 0) -> Optional[ProofNode]:
        """Recursively prove a goal, returning proof tree"""
        print(f"\n{'='*70}")
        print(f"[Depth {depth}] Proving: {goal_str}")
        print(f"{'='*70}")
        
        if depth > self.max_depth:
            print(f"✗ Max depth {self.max_depth} reached")
            return None
        
        goal = Goal(goal_str, depth)
        node = ProofNode(goal=goal_str, depth=depth)
        
        # Try 1: Direct proof (shallow solve)
        print("\n🔹 Attempting direct proof...")
        direct = self.llm.generate_proof(goal.statement)
        success, error = self.verifier.verify(goal.statement, direct)
        
        if success:
            print("✓ Direct proof works")
            node.proof = direct
            return node
        
        print("✗ Direct proof failed, trying with informal guidance...")
        
        # Try 2: With informal reasoning (deep solve)
        print("\n🔹 Generating informal proof...")
        informal = self.llm.informal_proof(goal.statement)
        node.informal = informal
        
        print(f"\n📝 Informal proof:\n{informal}\n")
        
        guided = self.llm.generate_proof(goal.statement, informal)
        success, error = self.verifier.verify(goal.statement, guided)
        
        if success:
            print("✓ Guided proof works")
            node.proof = guided
            return node
        
        print("✗ Guided proof failed, decomposing into subgoals...")
        
        # Try 3: Decompose and recurse
        print("\n🔹 Decomposing goal...")
        subgoal_stmts = self.llm.decompose(goal.statement, informal)
        
        if not subgoal_stmts:
            print("✗ No subgoals generated")
            return None
        
        print(f"\n✓ Generated {len(subgoal_stmts)} subgoals:")
        for i, sg in enumerate(subgoal_stmts, 1):
            print(f"  {i}. {sg}")
        
        # Prove each subgoal recursively
        subgoal_nodes = []
        for i, sg in enumerate(subgoal_stmts, 1):
            print(f"\n{'─'*70}")
            print(f"Proving subgoal {i}/{len(subgoal_stmts)}")
            print(f"{'─'*70}")
            
            sub_node = self.prove(sg, depth + 1)
            if sub_node is None:
                print(f"✗ Failed to prove subgoal {i}")
                return None
            subgoal_nodes.append(sub_node)
        
        # Try to combine subgoal proofs
        print(f"\n🔹 All subgoals proven, combining...")
        node.subgoals = subgoal_nodes
        
        # Ask LLM to combine the proofs
        combined = self._combine_proofs(goal.statement, subgoal_nodes)
        success, error = self.verifier.verify(goal.statement, combined)
        
        if success:
            print("✓ Combined proof works")
            node.proof = combined
            return node
        
        print("✗ Failed to combine subgoal proofs")
        return None
    
    def _combine_proofs(self, main_goal: str, subgoals: List[ProofNode]) -> str:
        """Combine subgoal proofs into main proof"""
        sg_info = "\n".join([
            f"SUBGOAL {i}: {sg.goal}\nPROOF: {sg.proof}"
            for i, sg in enumerate(subgoals, 1)
        ])
        
        prompt = f"""Combine these subgoal proofs into a proof of the main goal.

MAIN GOAL: {main_goal}

SUBGOAL PROOFS:
{sg_info}

Provide ONLY the Lean 4 tactics to prove the main goal, using the subgoal proofs."""
        
        return self.llm._interactive_prompt("COMBINE PROOFS", prompt)


# Example theorems with descriptions
EXAMPLES = {
    "1": {
        "name": "Addition with zero",
        "theorem": "∀ n : ℕ, n + 0 = n",
        "difficulty": "Easy",
        "description": "Every natural number plus zero equals itself"
    },
    "2": {
        "name": "Commutativity of addition",
        "theorem": "∀ n m : ℕ, n + m = m + n",
        "difficulty": "Medium",
        "description": "Addition is commutative for natural numbers"
    },
    "3": {
        "name": "Associativity of addition",
        "theorem": "∀ a b c : ℕ, (a + b) + c = a + (b + c)",
        "difficulty": "Medium",
        "description": "Addition is associative for natural numbers"
    },
    "4": {
        "name": "Multiplication with zero",
        "theorem": "∀ n : ℕ, n * 0 = 0",
        "difficulty": "Easy",
        "description": "Any number multiplied by zero equals zero"
    },
    "5": {
        "name": "Distributivity",
        "theorem": "∀ a b c : ℕ, a * (b + c) = a * b + a * c",
        "difficulty": "Hard",
        "description": "Multiplication distributes over addition"
    },
    "6": {
        "name": "Double negation",
        "theorem": "∀ p : Prop, ¬¬p → p",
        "difficulty": "Hard",
        "description": "Double negation elimination (requires classical logic)"
    },
    "7": {
        "name": "Successor addition",
        "theorem": "∀ n m : ℕ, n + Nat.succ m = Nat.succ (n + m)",
        "difficulty": "Medium",
        "description": "Adding a successor shifts the successor outside"
    },
    "8": {
        "name": "Distributive property (miniF2F: mathd_algebra_182)",
        "theorem": "∀ y : ℂ, 7 * (3 * y + 2) = 21 * y + 14",
        "difficulty": "Easy",
        "description": "Expand 7(3y+2) and show it equals 21y+14",
        "source": "miniF2F"
    },
    "9": {
        "name": "Complex number subtraction (miniF2F: mathd_algebra_48)",
        "theorem": "∀ q e : ℂ, q = 9 - 4 * Complex.I → e = -3 - 4 * Complex.I → q - e = 12",
        "difficulty": "Easy",
        "description": "Subtract two complex numbers",
        "source": "miniF2F"
    },
    "10": {
        "name": "Quadratic equation (miniF2F: mathd_numbertheory_48)",
        "theorem": "∀ b : ℕ, 0 < b → 3 * b ^ 2 + 2 * b + 1 = 57 → b = 4",
        "difficulty": "Medium",
        "description": "Solve 3b²+2b+1=57 for natural number b",
        "source": "miniF2F"
    },
    "11": {
        "name": "Square mod 4 (miniF2F: numbertheory_sqmod4in01d)",
        "theorem": "∀ a : ℤ, a ^ 2 % 4 = 0 ∨ a ^ 2 % 4 = 1",
        "difficulty": "Medium",
        "description": "Any integer squared mod 4 is either 0 or 1",
        "source": "miniF2F"
    },
    "12": {
        "name": "Induction sum (miniF2F: induction_sum2kp1npqsqm1)",
        "theorem": "∀ n : ℕ, (∑ k in Finset.range n, (2 * k + 3)) = (n + 1) ^ 2 - 1",
        "difficulty": "Hard",
        "description": "Sum of 2k+3 from k=0 to n-1 equals (n+1)²-1",
        "source": "miniF2F"
    }
}


def display_examples():
    """Display available examples"""
    print("\n" + "="*70)
    print("📚  AVAILABLE THEOREMS")
    print("="*70)
    for key, ex in EXAMPLES.items():
        print(f"\n[{key}] {ex['name']} ({ex['difficulty']})")
        print(f"    {ex['description']}")
        print(f"    Theorem: {ex['theorem']}")
    print("\n[0] Enter custom theorem")
    print("="*70)


def main():
    """Main interactive loop"""
    prover = Hilbert(max_depth=3)
    
    while True:
        display_examples()
        choice = input("\nSelect a theorem (or 'q' to quit): ").strip()
        
        if choice.lower() == 'q':
            print("\n👋 Goodbye!")
            break
        
        if choice == '0':
            theorem = input("\nEnter your theorem: ").strip()
            if not theorem:
                print("No theorem entered.")
                continue
        elif choice in EXAMPLES:
            theorem = EXAMPLES[choice]["theorem"]
            print(f"\n✓ Selected: {EXAMPLES[choice]['name']}")
        else:
            print("Invalid choice. Please try again.")
            continue
        
        print(f"\n🎯 Problem: {theorem}")
        
        # Attempt to prove
        result = prover.prove(theorem)
        
        # Display final result
        print("\n" + "="*70)
        print("📊  FINAL RESULT")
        print("="*70)
        
        if result and result.proof:
            print("✅ PROOF SUCCESSFUL!\n")
            print("="*70)
            print("🌳  COMPLETE PROOF TREE")
            print("="*70)
            print(result.to_string())
            print("\n" + "="*70)
            print("📝  FINAL LEAN PROOF")
            print("="*70)
            print(f"theorem example : {theorem} := by")
            print(f"  {result.proof}")
        else:
            print("❌ PROOF FAILED")
            if result:
                print("\nPartial proof tree:")
                print(result.to_string())
        
        print("\n" + "="*70)
        
        # Ask if user wants to continue
        continue_choice = input("\nProve another theorem? (y/n): ").strip().lower()
        if continue_choice != 'y':
            print("\n👋 Goodbye!")
            break


if __name__ == "__main__":
    main()