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
