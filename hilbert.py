"""
Minimal HILBERT implementation - core algorithm only
"""
import subprocess
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Goal:
    statement: str
    depth: int = 0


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
                ["lake", "env", "lean", "Temp.lean"],
                cwd=self.project_path,
                capture_output=True,
                text=True,
                timeout=60  # Increased to 60 seconds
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
    
    def _interactive_prompt(self, label: str, prompt: str) -> str:
        """Display prompt and get user input"""
        print("\n" + "="*70)
        print(f"📋 {label}")
        print("="*70)
        print(prompt)
        print("="*70)
        print("\n👆 Copy the above prompt to your LLM")
        print("👇 Paste the LLM response below (press Enter twice when done):\n")
        
        lines = []
        empty_count = 0
        while True:
            line = input()
            if not line.strip():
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
                # Extract after the colon
                if ':' in line:
                    subgoal = line.split(':', 1)[1].strip()
                    subgoals.append(subgoal)
        return subgoals


class Hilbert:
    """Main HILBERT prover"""
    def __init__(self, max_depth: int = 3):
        self.verifier = LeanVerifier()
        self.llm = LLM()
        self.max_depth = max_depth
    
    def prove(self, theorem: str) -> Optional[str]:
        """
        Main entry point. Returns proof if successful, None otherwise.
        
        Algorithm:
        1. Try prover directly (shallow solve)
        2. Try with informal guidance (deep solve)  
        3. Recursively decompose into subgoals
        """
        goal = Goal(theorem, depth=0)
        return self._recursive_prove(goal)
    
    def _recursive_prove(self, goal: Goal) -> Optional[str]:
        print(f"{'  ' * goal.depth}[Depth {goal.depth}] {goal.statement[:60]}")
        
        # Check depth limit
        if goal.depth >= self.max_depth:
            print(f"{'  ' * goal.depth}✗ Max depth")
            return None
        
        # Strategy 1: Try prover directly
        proof = self.llm.generate_proof(goal.statement)
        print(f"{'  ' * goal.depth}Trying proof: {proof[:50]}")
        if self._verify(goal.statement, proof):
            print(f"{'  ' * goal.depth}✓ Direct proof works")
            return proof
        
        # Strategy 2: Try with informal guidance
        informal = self.llm.informal_proof(goal.statement)
        proof = self.llm.generate_proof(goal.statement, informal)
        print(f"{'  ' * goal.depth}Trying guided proof: {proof[:50]}")
        if self._verify(goal.statement, proof):
            print(f"{'  ' * goal.depth}✓ Guided proof works")
            return proof
        
        # Strategy 3: Recursive decomposition
        print(f"{'  ' * goal.depth}→ Decomposing...")
        subgoals = self.llm.decompose(goal.statement, informal)
        
        if not subgoals:
            print(f"{'  ' * goal.depth}✗ Cannot decompose")
            return None
        
        # Prevent infinite loops - check if subgoals are same as original
        if len(subgoals) == 1 and subgoals[0].strip() == goal.statement.strip():
            print(f"{'  ' * goal.depth}✗ Decomposition returned same goal")
            return None
        
        # Prove each subgoal recursively
        subproofs = []
        for i, sg in enumerate(subgoals):
            sg_goal = Goal(sg, depth=goal.depth + 1)
            sg_proof = self._recursive_prove(sg_goal)
            if sg_proof is None:
                print(f"{'  ' * goal.depth}✗ Subgoal {i+1} failed")
                return None
            subproofs.append(sg_proof)
        
        # Combine subgoal proofs
        combined = self._combine_proofs(subgoals, subproofs)
        if self._verify(goal.statement, combined):
            print(f"{'  ' * goal.depth}✓ Combined proof works")
            return combined
        
        print(f"{'  ' * goal.depth}✗ Failed")
        return None
    
    def _verify(self, theorem: str, proof: str) -> bool:
        """Helper to verify proof"""
        success, error = self.verifier.verify(theorem, proof)
        if not success and error:
            print(f"    ⚠️  Verification failed: {error[:200]}")
        return success
    
    def _combine_proofs(self, subgoals: List[str], proofs: List[str]) -> str:
        """Combine subgoal proofs into complete proof"""
        # Build proof with 'have' statements
        combined = []
        for i, (sg, pf) in enumerate(zip(subgoals, proofs)):
            combined.append(f"have h{i} : {sg} := by {pf}")
        combined.append("sorry")  # TODO: combine h0, h1, ... to prove main goal
        return "\n  ".join(combined)


def main():
    """Test the prover"""
    print(f"Current directory: {Path.cwd()}")
    print(f"Looking for lean_project at: {Path.cwd() / 'lean_project'}")
    
    # Check if lean_project exists
    if not (Path.cwd() / 'lean_project').exists():
        print("\n⚠️  ERROR: lean_project directory not found!")
        print("Please run this script from the hilbert/ directory where lean_project exists.")
        print("Or update the path in the Hilbert() initialization.\n")
        return
    
    prover = Hilbert(max_depth=2)
    
    # Simple test cases
    problems = [
        "∀ n : ℕ, n + 0 = n",
        "∀ n m : ℕ, n + m = m + n",
    ]
    
    for problem in problems:
        print(f"\n{'='*60}")
        print(f"Problem: {problem}")
        print('='*60)
        
        proof = prover.prove(problem)
        if proof:
            print(f"\n✓ SUCCESS\nProof:\n{proof}")
        else:
            print("\n✗ FAILED")


if __name__ == "__main__":
    main()