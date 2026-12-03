# Reference fixtures

`phenol.sdf` is a small, generated 3D phenol structure with explicit
hydrogens. It was generated with Open Babel 2.4.1 using:

```text
obabel -:"c1ccccc1O" -O phenol.sdf --gen3d
```

`phenol_query.json` was generated from that saved structure by the original
Pharmer reference executable:

```text
pharmer pharma -in phenol.sdf -out phenol_query.json
```

The fixture is included for software regression, not as a representative
chemical benchmark. The structure and query are small, redistributable test
data generated for this project.

`feature_panel/` adds six small molecules from explicit SMILES strings. Their
3D structures were generated with RDKit 2026.09.2 using ETKDGv3 (random seed
1729), explicit hydrogens, and MMFF optimization. The source strings and
generation script are included in `scripts/generate_feature_fixtures.py`.
This panel exercises aromatic, hydrogen-bond donor/acceptor, positive-ion,
negative-ion, and hydrophobic feature perception. It is a regression fixture,
not a real-library benchmark.

`conformers/acetaminophen_pair.sdf` contains two distinct ETKDGv3/MMFF
conformers with the same title. The native database loader groups sequential
SDF records with identical titles as conformations of one molecule.

`repeated_features/biphenyl.sdf` is generated from `c1ccc(-c2ccccc2)cc1`
with the same RDKit ETKDGv3/MMFF settings. Its generated query contains two
aromatic and two hydrophobic points; the reference and Windows builds both
match the full query back to the source molecule.
