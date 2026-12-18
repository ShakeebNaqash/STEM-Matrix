"""Seed corpus: ORIGINAL short summaries (not copied text). Page numbers are placeholders.
Replace by running corpus/ingest.py and pointing STEMMATRIX_CHUNKS at chunks.jsonl."""
BOOKS = {
    "calc-1": {"title": "OpenStax Calculus Volume 1", "short_title": "Calculus Volume 1", "subject": "Engineering mathematics"},
    "phys-2": {"title": "OpenStax University Physics Volume 2", "short_title": "University Physics Vol 2", "subject": "Physics"},
}
P = []
def add(id, book, chapter, section, page, text):
    P.append(dict(chunk_id=id, book_id=book, chapter=chapter, section=section, page=page, text=text))

add("calc1-power", "calc-1", "Integration", "The power rule", 1,
    "The power rule for integration says the antiderivative of x to the n is x to the n plus one, divided by n plus one, for any n other than minus one. Add an arbitrary constant for an indefinite integral.")
add("calc1-ftc", "calc-1", "Integration", "Fundamental theorem of calculus", 2,
    "The fundamental theorem of calculus links derivatives and integrals. To evaluate a definite integral of f from a to b, find an antiderivative F and compute F of b minus F of a.")
add("calc1-ibp", "calc-1", "Integration", "Integration by parts", 3,
    "Integration by parts comes from the product rule. The integral of u dv equals u times v minus the integral of v du. Choose u so that its derivative is simpler than u itself.")
add("calc1-deriv-power", "calc-1", "Derivatives", "The power rule for derivatives", 4,
    "The derivative of x to the n is n times x to the n minus one. Constants carry through the derivative, and the derivative of a sum is the sum of the derivatives.")
add("calc1-chain", "calc-1", "Derivatives", "The chain rule", 5,
    "The chain rule differentiates a composition. The derivative of f of g of x equals the derivative of f evaluated at g of x, multiplied by the derivative of g.")
add("calc1-product", "calc-1", "Derivatives", "The product rule", 6,
    "The product rule says the derivative of u times v is u prime times v plus u times v prime.")
add("phys2-coulomb", "phys-2", "Electric charges and fields", "Coulomb's law", 7,
    "Coulomb's law gives the electric force between two point charges. The force is proportional to the product of the charges and inversely proportional to the square of the distance between them.")
add("phys2-efield", "phys-2", "Electric charges and fields", "Electric field", 8,
    "An electric field describes the force per unit positive test charge at each point in space. Electric fields point away from positive charges and toward negative charges.")
add("phys2-gauss", "phys-2", "Gauss's law", "Gauss's law", 9,
    "Gauss's law states that the net electric flux through a closed surface equals the enclosed charge divided by the permittivity of free space. It is most useful when the charge distribution has symmetry.")
add("phys2-bfield", "phys-2", "Magnetic forces and fields", "Magnetic field", 10,
    "A magnetic field exerts a force on moving charges. The force is perpendicular to both the velocity and the field, so a magnetic force does no work on the charge.")
add("phys2-faraday", "phys-2", "Electromagnetic induction", "Faraday's law", 11,
    "Faraday's law says a changing magnetic flux through a loop induces an emf. The size of the emf equals the rate of change of the flux.")
add("phys2-lenz", "phys-2", "Electromagnetic induction", "Lenz's law", 12,
    "Lenz's law gives the direction of an induced emf. The induced current produces a magnetic field that opposes the change in flux that caused it. This is the meaning of the minus sign in Faraday's law.")

CHAPTERS = {}
for p in P:
    CHAPTERS.setdefault(p["book_id"], {})[p["chapter"].lower().replace(" ", "-").replace("'", "")] = p["chapter"]

FLASHCARDS = [
    ("Power rule for integration", "\\int x^n\\,dx", "The antiderivative of x^n is x^(n+1)/(n+1), plus a constant, for n not equal to -1.", "calc1-power"),
    ("Fundamental theorem of calculus", "\\int_a^b f(x)\\,dx = F(b)-F(a)", "A definite integral is an antiderivative evaluated at the upper limit minus the lower limit.", "calc1-ftc"),
    ("Integration by parts", "\\int u\\,dv", "u v minus the integral of v du.", "calc1-ibp"),
    ("Chain rule", "\\frac{d}{dx}f(g(x))", "f prime of g(x), times g prime of x.", "calc1-chain"),
    ("Product rule", "(uv)'", "u' v plus u v'.", "calc1-product"),
    ("Lenz's law", None, "The induced current opposes the change in flux that produced it.", "phys2-lenz"),
    ("Faraday's law", "\\varepsilon = -\\frac{d\\Phi}{dt}", "The induced emf equals minus the rate of change of magnetic flux.", "phys2-faraday"),
    ("Gauss's law", "\\oint \\vec E\\cdot d\\vec A = \\frac{Q}{\\varepsilon_0}", "Net electric flux through a closed surface equals enclosed charge over epsilon-zero.", "phys2-gauss"),
]
