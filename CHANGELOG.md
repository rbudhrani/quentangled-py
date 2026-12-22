# Changelog

## [0.3.0](https://github.com/rbudhrani/quentangled-py/compare/quentangled-py-v0.2.0...quentangled-py-v0.3.0) (2026-12-22)


### Features

* Added functions to visualise the circuit using both text and latex. ([#18](https://github.com/rbudhrani/quentangled-py/issues/18)) ([497af41](https://github.com/rbudhrani/quentangled-py/commit/497af41e019b916a931e3a0ccff6724663cd4b29))
* Added optional readout error per qubit. ([#21](https://github.com/rbudhrani/quentangled-py/issues/21)) ([ccecae1](https://github.com/rbudhrani/quentangled-py/commit/ccecae14a368339f4a1a1bd38a8a36c210784525))

## [0.2.0](https://github.com/rbudhrani/quentangled-py/compare/quentangled-py-v0.1.0...quentangled-py-v0.2.0) (2026-12-11)


### Features

* Added function to plot probabilities of the states using the `seaborn` library. ([#10](https://github.com/rbudhrani/quentangled-py/issues/10)) ([0b9afd6](https://github.com/rbudhrani/quentangled-py/commit/0b9afd6c8ccaec12d7d9815dcf82c6707b21ed39))
* Added helper functions to get non zero probability states, thresholded probability states and the Shannon entropy of the probability distribution. ([#9](https://github.com/rbudhrani/quentangled-py/issues/9)) ([9f99b8c](https://github.com/rbudhrani/quentangled-py/commit/9f99b8ca3e45454fe9ea429d5fc4421781c8cf7a))
* Added helper functions to improve the readability of state probabilities and implemented the `__repr__` function for `SimulationResult`. ([#8](https://github.com/rbudhrani/quentangled-py/issues/8)) ([d28653d](https://github.com/rbudhrani/quentangled-py/commit/d28653d7eb386031329bcabdf25aeea0c6e5b09a))
* Updated wrapper to use the state preparation error feature from the crate. ([#3](https://github.com/rbudhrani/quentangled-py/issues/3)) ([1e9a53b](https://github.com/rbudhrani/quentangled-py/commit/1e9a53b891d6d39ef820e5539edd057506630212))


### Bug Fixes

* Added handling for `StateVectorSizeOverflow` and `AllocationFailed` errors from the rust backend. ([#12](https://github.com/rbudhrani/quentangled-py/issues/12)) ([cadde17](https://github.com/rbudhrani/quentangled-py/commit/cadde173ad91919ab0faa1db1965d4e2318c98ab))
* Qubit indices out of range return a probability value of `None`. ([#15](https://github.com/rbudhrani/quentangled-py/issues/15)) ([da6bed0](https://github.com/rbudhrani/quentangled-py/commit/da6bed0485b92d5a3927eff347985b1ffd744e52))


### Performance Improvements

* Format every basis-state label after filtering. ([#16](https://github.com/rbudhrani/quentangled-py/issues/16)) ([ca3f2db](https://github.com/rbudhrani/quentangled-py/commit/ca3f2dba083df6c84274c4915dbd7de26adf5ed8))

## [0.1.0](https://github.com/rbudhrani/quentangled-py/compare/quentangled-py-v0.0.1...quentangled-py-v0.1.0) (2026-11-10)


### Features

* Initial release ([3b24294](https://github.com/rbudhrani/quentangled-py/commit/3b242948c017aee1e56ab7f4d8e3a2af2f7e1c2a))
