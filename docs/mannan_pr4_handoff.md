# Training-only preprocessing

The [preprocessing module](../resl/mannan_preprocessing.py) fits numerical statistics and category encodings on training loans. Six numerical fields produce twelve entries, each pairing a scaled value with a missing indicator. The three categorical fields add seventeen entries, including slots for missing and unknown levels. The [input contract](data_contract.md) identifies the nine permitted fields.

[Research documentation](README.md) · [Earlier revisions](https://github.com/HazimAli07/resl-capstone/commits/main/docs/mannan_pr4_handoff.md)
