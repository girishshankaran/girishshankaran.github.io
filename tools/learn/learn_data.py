# -*- coding: utf-8 -*-
# Worked-example topics for the ZetaShift Labs "Learn" section.
# Add a new topic by appending a dict to TOPICS and re-running build_learn.py.
M = lambda s: f'<span class="math">{s}</span>'

TOPICS = [
dict(
 slug="pythagoras-theorem-worked-example", subject="Maths", level="Grades 8–10",
 title="Pythagoras Theorem: A Worked Example",
 desc="Learn the Pythagoras theorem step by step: find the hypotenuse of a right-angled triangle with legs 6 and 8, with common mistakes and practice questions.",
 lead="The Pythagoras theorem links the three sides of a right-angled triangle. Here is how to use it, one step at a time.",
 problem="A right-angled triangle has legs of length 6 and 8. Find the length of the hypotenuse.",
 idea=f"In a right-angled triangle, the square of the hypotenuse (the side opposite the right angle) equals the sum of the squares of the other two sides: {M('a² + b² = c²')}.",
 steps=[
  ("Identify the sides", f"The legs are {M('a = 6')} and {M('b = 8')}. The hypotenuse {M('c')} is unknown, and it is always the longest side."),
  ("Write the theorem", M("a² + b² = c²")),
  ("Substitute the values", f"{M('6² + 8² = c²')}, so {M('36 + 64 = c²')}, which gives {M('c² = 100')}."),
  ("Take the square root", f"{M('c = √100 = 10')}. A length cannot be negative, so we ignore −10."),
 ],
 answer="The hypotenuse is 10 units.",
 mistakes=[
  "Using the theorem on a triangle that is not right-angled. It only works when one angle is 90°.",
  "Treating a leg as the hypotenuse. The hypotenuse is always the longest side, opposite the right angle.",
  "Stopping at c² = 100 and forgetting to take the square root.",
 ],
 practice=[
  ("A right-angled triangle has legs 5 and 12. Find the hypotenuse.", "c² = 25 + 144 = 169, so c = 13."),
  ("A 10 m ladder reaches 8 m up a wall. How far is the foot of the ladder from the wall?", "The ladder is the hypotenuse. Distance² = 10² − 8² = 100 − 64 = 36, so the distance is 6 m."),
 ],
),
dict(
 slug="solve-quadratic-by-factoring", subject="Maths", level="Grades 9–11",
 title="Solve a Quadratic Equation by Factoring",
 desc="Solve x² − 5x + 6 = 0 by factoring: find two numbers, write the factors, and read off both solutions. Includes a check, common mistakes and practice questions.",
 lead="Factoring turns a quadratic equation into two simple equations. Here is the method on a classic example.",
 problem="Solve x² − 5x + 6 = 0.",
 idea=f"If a product is zero, at least one of its factors is zero. So if a quadratic can be written as {M('(x − p)(x − q) = 0')}, the solutions are {M('x = p')} and {M('x = q')}.",
 steps=[
  ("Check the equation equals zero", f"It already does: {M('x² − 5x + 6 = 0')}."),
  ("Find two numbers", f"We need two numbers that multiply to {M('+6')} and add to {M('−5')}. They are {M('−2')} and {M('−3')}."),
  ("Write the factors", M("(x − 2)(x − 3) = 0")),
  ("Set each factor to zero", f"{M('x − 2 = 0')} gives {M('x = 2')}, and {M('x − 3 = 0')} gives {M('x = 3')}."),
  ("Check both answers", "For x = 2: 4 − 10 + 6 = 0 ✓. For x = 3: 9 − 15 + 6 = 0 ✓."),
 ],
 answer="x = 2 or x = 3",
 mistakes=[
  "Getting a sign wrong. If the middle term is −5x and the last term is +6, both numbers must be negative.",
  "Giving only one solution. A quadratic can have two.",
  "Factoring before moving every term to one side, so the equation does not equal 0.",
 ],
 practice=[
  ("Solve x² + 7x + 12 = 0.", "Two numbers that multiply to 12 and add to 7 are 3 and 4. (x + 3)(x + 4) = 0, so x = −3 or x = −4."),
  ("Solve x² − 9 = 0.", "This is a difference of squares: (x − 3)(x + 3) = 0, so x = 3 or x = −3."),
 ],
),
dict(
 slug="newtons-second-law-worked-example", subject="Physics", level="Grades 9–11",
 title="Newton's Second Law (F = ma): A Worked Example",
 desc="Use F = ma to find acceleration: a 2 kg box pushed with a 10 N net force. Step by step with units, common mistakes and practice questions.",
 lead="Newton's second law connects force, mass and acceleration. Here is how to apply it to a simple problem.",
 problem="A 2 kg box is pushed across a smooth floor with a net force of 10 N. What is its acceleration?",
 idea=f"Newton's second law says the net force on an object equals its mass times its acceleration: {M('F = ma')}. Rearranged, {M('a = F ÷ m')}.",
 steps=[
  ("List what you know", "Net force F = 10 N and mass m = 2 kg. We want the acceleration a."),
  ("Choose the formula", f"{M('F = ma')}, so {M('a = F ÷ m')}."),
  ("Substitute", f"{M('a = 10 ÷ 2 = 5')}."),
  ("Add the unit", f"Since 1 N = 1 kg·m/s², the answer is in metres per second squared: {M('5 m/s²')}."),
 ],
 answer="The acceleration is 5 m/s².",
 mistakes=[
  "Using grams instead of kilograms. Convert to kg first.",
  "Using one force when several act. Use the net (overall) force.",
  "Confusing mass (in kg) with weight, which is a force measured in newtons.",
 ],
 practice=[
  ("A 5 kg trolley has a net force of 20 N acting on it. Find its acceleration.", "a = F ÷ m = 20 ÷ 5 = 4 m/s²."),
  ("A 1000 kg car accelerates at 3 m/s². What net force acts on it?", "F = ma = 1000 × 3 = 3000 N."),
 ],
),
dict(
 slug="balancing-chemical-equations", subject="Chemistry", level="Grades 9–10",
 title="Balancing Chemical Equations: A Worked Example",
 desc="Balance H₂ + O₂ → H₂O step by step by counting atoms on both sides. Includes common mistakes and practice questions.",
 lead="A balanced equation has the same number of each kind of atom on both sides. Here is a reliable way to get there.",
 problem="Balance this equation: H₂ + O₂ → H₂O",
 idea="Atoms are not created or destroyed in a chemical reaction, so each element must appear the same number of times on both sides. Change the <em>coefficients</em> (the numbers in front of formulas), never the subscripts.",
 steps=[
  ("Count the atoms on each side", "Left: 2 H and 2 O. Right: 2 H and 1 O. Oxygen is unbalanced."),
  ("Balance oxygen", f"Put a 2 in front of H₂O: {M('H₂ + O₂ → 2H₂O')}. Oxygen is now 2 on each side, but hydrogen is 2 on the left and 4 on the right."),
  ("Balance hydrogen", f"Put a 2 in front of H₂: {M('2H₂ + O₂ → 2H₂O')}."),
  ("Recount to check", "Left: 4 H and 2 O. Right: 4 H and 2 O. The equation is balanced ✓."),
 ],
 answer="2H₂ + O₂ → 2H₂O",
 mistakes=[
  "Changing a subscript (for example H₂O to H₂O₂). That changes the substance itself.",
  "Not recounting every element after each change.",
  "Leaving a fractional coefficient in the final answer. Multiply through to get whole numbers.",
 ],
 practice=[
  ("Balance: N₂ + H₂ → NH₃", "N₂ + 3H₂ → 2NH₃, with 2 N and 6 H on each side."),
  ("Balance: Mg + O₂ → MgO", "2Mg + O₂ → 2MgO, with 2 Mg and 2 O on each side."),
 ],
),
dict(
 slug="binary-to-decimal-worked-example", subject="Computer Science", level="Grades 9–11",
 title="Binary to Decimal: A Worked Example",
 desc="Convert the binary number 1011 to decimal using place values (8, 4, 2, 1). Includes common mistakes and practice questions.",
 lead="Computers store numbers in binary. Here is how to read a binary number as an everyday decimal number.",
 problem="Convert the binary number 1011 to decimal.",
 idea="Binary uses only the digits 0 and 1. Each position is worth a power of 2, starting with 1 on the right: 1, 2, 4, 8, 16, and so on. Add up the place values wherever there is a 1.",
 steps=[
  ("Write the place values", "From right to left the place values are 1, 2, 4, 8. So 1011 has a 1 in the 8s place, a 0 in the 4s place, a 1 in the 2s place and a 1 in the 1s place."),
  ("Multiply each digit by its place value", M("1×8 + 0×4 + 1×2 + 1×1")),
  ("Add", f"{M('8 + 0 + 2 + 1 = 11')}."),
 ],
 answer="1011 in binary is 11 in decimal.",
 mistakes=[
  "Reading the place values from left to right. The smallest value (1) is on the right.",
  "Forgetting that each place doubles: 1, 2, 4, 8, 16.",
  "Adding the place values where the digit is 0. Only count the 1s.",
 ],
 practice=[
  ("Convert binary 1101 to decimal.", "8 + 4 + 0 + 1 = 13."),
  ("Convert decimal 10 to binary.", "10 = 8 + 2, so there is a 1 in the 8s and 2s places: 1010."),
 ],
),
dict(
 slug="mole-concept-worked-example", subject="Chemistry", level="Grades 9–11",
 title="The Mole Concept: A Worked Example",
 desc="Find the number of moles in 18 g of water using moles = mass ÷ molar mass. Step by step with common mistakes and practice questions.",
 lead="The mole lets chemists count huge numbers of tiny particles by weighing them. Here is the basic calculation.",
 problem="How many moles are in 18 g of water? (H = 1, O = 16)",
 idea=f"The number of moles equals the mass divided by the molar mass: {M('n = m ÷ M')}. One mole contains 6.022 × 10²³ particles (Avogadro's number).",
 steps=[
  ("Find the molar mass of water", f"H₂O has 2 hydrogen atoms and 1 oxygen atom: {M('2(1) + 16 = 18 g/mol')}."),
  ("Write the formula", M("n = m ÷ M")),
  ("Substitute", f"{M('n = 18 ÷ 18 = 1')}."),
  ("State the answer with units", "The sample is 1 mole of water."),
 ],
 answer="18 g of water is 1 mole, which contains 6.022 × 10²³ molecules.",
 mistakes=[
  "Using the mass of one atom instead of the molar mass of the whole molecule.",
  "Forgetting to count every atom in the formula, such as the 2 hydrogen atoms in H₂O.",
  "Mixing grams and kilograms. Molar mass is in g/mol.",
 ],
 practice=[
  ("How many moles are in 36 g of water?", "36 ÷ 18 = 2 mol."),
  ("What is the mass of 0.5 mol of NaCl? (Na = 23, Cl = 35.5)", "Molar mass = 23 + 35.5 = 58.5 g/mol. Mass = 0.5 × 58.5 = 29.25 g."),
 ],
),
dict(
 slug="ohms-law-worked-example", subject="Physics", level="Grades 9–11",
 title="Ohm's Law: A Worked Example",
 desc="Use Ohm's law (V = IR) to find the current through a 4 Ω resistor connected to a 12 V battery. Step by step with common mistakes and practice questions.",
 lead="Ohm's law relates voltage, current and resistance. Here is how to use it to find a current.",
 problem="A 12 V battery is connected across a 4 Ω resistor. What current flows through the resistor?",
 idea=f"For a conductor at constant temperature, voltage, current and resistance are related by {M('V = I × R')}. So {M('I = V ÷ R')}.",
 steps=[
  ("List what you know", "Voltage V = 12 V and resistance R = 4 Ω. We want the current I."),
  ("Rearrange the formula", M("I = V ÷ R")),
  ("Substitute", f"{M('I = 12 ÷ 4 = 3')}."),
  ("Add the unit", f"Current is measured in amperes: {M('3 A')}."),
 ],
 answer="The current is 3 A.",
 mistakes=[
  "Rearranging the formula the wrong way. From V = IR: I = V ÷ R and R = V ÷ I.",
  "Forgetting to convert milliamps (mA) to amps, or kilohms (kΩ) to ohms.",
  "Applying Ohm's law to a component whose resistance changes strongly with temperature, such as a lamp filament.",
 ],
 practice=[
  ("A 9 V supply is connected across a 3 Ω resistor. Find the current.", "I = V ÷ R = 9 ÷ 3 = 3 A."),
  ("A current of 2 A flows through a 5 Ω resistor. What is the voltage across it?", "V = I × R = 2 × 5 = 10 V."),
 ],
),
dict(
 slug="ph-of-a-solution-worked-example", subject="Chemistry", level="Grades 10–12",
 title="Calculating pH: A Worked Example",
 desc="Find the pH of a solution with [H⁺] = 0.001 mol/L using pH = −log₁₀[H⁺]. Step by step with common mistakes and practice questions.",
 lead="pH tells you how acidic or basic a solution is. Here is how to calculate it from the hydrogen ion concentration.",
 problem="A solution has a hydrogen ion concentration [H⁺] of 0.001 mol/L. Find its pH.",
 idea=f"pH measures acidity: {M('pH = −log₁₀[H⁺]')}, with [H⁺] in mol/L. At 25 °C, a pH below 7 is acidic, 7 is neutral and above 7 is basic.",
 steps=[
  ("Write [H⁺] as a power of 10", f"{M('0.001 = 10⁻³')}."),
  ("Apply the formula", f"{M('pH = −log₁₀(10⁻³)')}."),
  ("Simplify", f"The logarithm of 10⁻³ is −3, so {M('pH = −(−3) = 3')}."),
  ("Interpret the result", "A pH of 3 is below 7, so the solution is acidic."),
 ],
 answer="pH = 3 (acidic).",
 mistakes=[
  "Forgetting the minus sign in front of the logarithm.",
  "Confusing pH with [H⁺]. A lower pH means a higher hydrogen ion concentration.",
  "Using a concentration that is not in mol/L.",
 ],
 practice=[
  ("Find the pH when [H⁺] = 10⁻⁵ mol/L.", "pH = −log₁₀(10⁻⁵) = 5."),
  ("A solution has pH 2. What is [H⁺]?", "[H⁺] = 10⁻² mol/L = 0.01 mol/L."),
 ],
),
]
