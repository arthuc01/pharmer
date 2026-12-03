"""Regenerate the small 3D feature-perception fixtures with RDKit."""

import argparse
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import AllChem


MOLECULES = {
    "acetaminophen": "CC(=O)Nc1ccc(O)cc1",
    "adenine": "Nc1ncnc2[nH]cnc12",
    "benzoate": "O=C([O-])c1ccccc1",
    "guanidinium": "C(=[NH2+])(N)N",
    "imidazole": "c1ncc[nH]1",
    "p_aminobenzoate": "Nc1ccc(C(=O)[O-])cc1",
}

REPEATED_FEATURES = {
    "biphenyl": "c1ccc(-c2ccccc2)cc1",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    for name, smiles in MOLECULES.items():
        molecule = Chem.AddHs(Chem.MolFromSmiles(smiles))
        parameters = AllChem.ETKDGv3()
        parameters.randomSeed = 1729
        if AllChem.EmbedMolecule(molecule, parameters) < 0:
            raise RuntimeError(f"Could not generate coordinates for {name}")
        AllChem.MMFFOptimizeMolecule(molecule, maxIters=500)
        molecule.SetProp("_Name", name)
        writer = Chem.SDWriter(str(args.output / f"{name}.sdf"))
        writer.write(molecule)
        writer.close()

    repeated_directory = args.output.parent / "repeated_features"
    repeated_directory.mkdir(parents=True, exist_ok=True)
    for name, smiles in REPEATED_FEATURES.items():
        molecule = Chem.AddHs(Chem.MolFromSmiles(smiles))
        parameters = AllChem.ETKDGv3()
        parameters.randomSeed = 1729
        if AllChem.EmbedMolecule(molecule, parameters) < 0:
            raise RuntimeError(f"Could not generate coordinates for {name}")
        AllChem.MMFFOptimizeMolecule(molecule, maxIters=500)
        molecule.SetProp("_Name", name)
        writer = Chem.SDWriter(str(repeated_directory / f"{name}.sdf"))
        writer.write(molecule)
        writer.close()

    conformer_directory = args.output.parent / "conformers"
    conformer_directory.mkdir(parents=True, exist_ok=True)
    writer = Chem.SDWriter(str(conformer_directory / "acetaminophen_pair.sdf"))
    for seed in (1729, 1731):
        molecule = Chem.AddHs(Chem.MolFromSmiles(MOLECULES["acetaminophen"]))
        parameters = AllChem.ETKDGv3()
        parameters.randomSeed = seed
        if AllChem.EmbedMolecule(molecule, parameters) < 0:
            raise RuntimeError(f"Could not generate acetaminophen conformer {seed}")
        AllChem.MMFFOptimizeMolecule(molecule, maxIters=500)
        molecule.SetProp("_Name", "acetaminophen-conformer-pair")
        writer.write(molecule)
    writer.close()


if __name__ == "__main__":
    main()
