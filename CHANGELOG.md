# Changelog

## [5.0.0](https://github.com/smorinlabs/py-launch-blueprint/compare/v4.2.0...v5.0.0) (2027-01-02)


### ⚠ BREAKING CHANGES

* **core:** Bare pip install py-launch-blueprint now installs only pydantic (base library). Install py-launch-blueprint[cli] for the plbp CLI, [http] for the live Py API adapter, [config] for TOML writes, and [logging] for structlog. CLIResult, rich_link, ExitCode, core/format.py, and core/logging.py moved out of py_launch_blueprint.core.

### Features

* **core:** isolate core library with minimal base deps and enforcement ([b3b102b](https://github.com/smorinlabs/py-launch-blueprint/commit/b3b102bcc5aa93574aa103e159511cfaa3fd0a67))
* **test:** add selective inner-loop TIA and race-free pre-push suite ([87d0a7f](https://github.com/smorinlabs/py-launch-blueprint/commit/87d0a7fe1f547bacf10becda8e08a275a0759c79))


### Bug Fixes

* align press setup guidance with template ci ([c8f3cd5](https://github.com/smorinlabs/py-launch-blueprint/commit/c8f3cd56f6b71c4a76deb4118b3d66596ce79ce5))
* **checks:** harden api compat checks and per-module dep enforcement ([15d9f4e](https://github.com/smorinlabs/py-launch-blueprint/commit/15d9f4e6b75e55829e4560b301f380acbea147de))
* **ci:** pass bandit msg-template safely in Justfile ([c843528](https://github.com/smorinlabs/py-launch-blueprint/commit/c843528a534e0695e31853d939ee74e4190a2991))
* **ci:** preserve pytest positional arguments ([5732380](https://github.com/smorinlabs/py-launch-blueprint/commit/57323803427667d36ad0b948f996e5b651b1e99b))
* **ci:** read OpenAPI base spec from local BASE_SHA without git fetch ([482bf95](https://github.com/smorinlabs/py-launch-blueprint/commit/482bf954f3b4fe2195c5f41762ec2f8770073456))
* **ci:** sync all extras in ci-local and check staged files ([05b6562](https://github.com/smorinlabs/py-launch-blueprint/commit/05b6562b403ced57cadd9c69d1d3a0086b844d0a))
* **ci:** write sphinx html to RUNNER_TEMP and use binary oasdiff ([b4c47f1](https://github.com/smorinlabs/py-launch-blueprint/commit/b4c47f1a5a66f2f886fe9a959b75860a7a75ea21))
* **cli:** escape plain table cells and flatten markdown newlines ([5a9396e](https://github.com/smorinlabs/py-launch-blueprint/commit/5a9396ee98bfc55e35052832ab7420bb6841be66))
* **hooks:** scrub git local env vars before running pre-push pytest ([ba9ca19](https://github.com/smorinlabs/py-launch-blueprint/commit/ba9ca19cfe2fe8347c6957e472909e5355f6771a))
* **muse:** allow replay of retired contributor audit runs ([225a30a](https://github.com/smorinlabs/py-launch-blueprint/commit/225a30aeef1401d25ec0eae1123eb82e9849a6ec))
* **muse:** guard non-string historic model in triage replay ([44ab865](https://github.com/smorinlabs/py-launch-blueprint/commit/44ab8654be0d9a4eb355fa15ebf858a5dd9e0c41))
* skip press verify where the wheel is missing ([e14e9cf](https://github.com/smorinlabs/py-launch-blueprint/commit/e14e9cf354e252b777829b011887be5a318fda08))
* **test:** address PR [#642](https://github.com/smorinlabs/py-launch-blueprint/issues/642) review feedback on TIA and pre-push ([c16fff8](https://github.com/smorinlabs/py-launch-blueprint/commit/c16fff84c7cda2af9db3fe5936279d06d1ae358b))
* **typing:** replace Any return types on lazy loaders ([4d98aab](https://github.com/smorinlabs/py-launch-blueprint/commit/4d98aab8f8a6940836150d4f852ec64533e8274e))


### Dependencies

* **deps-dev:** bump cogapp ([d385796](https://github.com/smorinlabs/py-launch-blueprint/commit/d385796376a6e65f0932d09c08ca050a425ff378))
* **deps-dev:** bump the lint-and-format group across 1 directory with 3 updates ([9576c67](https://github.com/smorinlabs/py-launch-blueprint/commit/9576c6750ac87a5d246c779df5d665d2d9140d08))
* **deps:** bump docutils from 0.22.4 to 0.23.1 ([91ff444](https://github.com/smorinlabs/py-launch-blueprint/commit/91ff444787637955313eaa081653dea3e2fb9dcb))
* **deps:** bump filelock from 4.2.1 to 4.3.0 ([ab28d70](https://github.com/smorinlabs/py-launch-blueprint/commit/ab28d70a7956e61acb631163b5e7b3272979a8bd))
* **deps:** move template-press to 6.1.0 for linux arm64 ([d9bd370](https://github.com/smorinlabs/py-launch-blueprint/commit/d9bd3707ee315b42de9a5a2f862527aa62f7541f))
* **deps:** move template-press to 7.0.0 ([bc36444](https://github.com/smorinlabs/py-launch-blueprint/commit/bc36444dbf8a3673c3d532ec49c8ceba506c8d5e))
* **deps:** move template-press to 7.1.0 ([47d96f7](https://github.com/smorinlabs/py-launch-blueprint/commit/47d96f786a0793a3a02ecb821ddbd54c0d74cdbe))
* **deps:** move template-press to the rust 6.0.2 release ([dffa6c0](https://github.com/smorinlabs/py-launch-blueprint/commit/dffa6c00867402f6e6d66e02eecc2636f6059919))
* **deps:** update astral tooling to uv 0.13.12, ruff 0.17.6, and ty 1.0.0 ([41e19a3](https://github.com/smorinlabs/py-launch-blueprint/commit/41e19a3aa3829d39c28a04ab59fe6460816a2372))

## [4.2.0](https://github.com/smorinlabs/py-launch-blueprint/compare/v4.1.0...v4.2.0) (2026-11-26)


### Features

* **bootstrap:** support global invocation of new-python-project skill ([f88cc11](https://github.com/smorinlabs/py-launch-blueprint/commit/f88cc11c4d1b6b7dce13bb7c94228f9176de40e3))
* **press:** keep difftree-pr-comment workflow in stamped children ([b42b2e6](https://github.com/smorinlabs/py-launch-blueprint/commit/b42b2e6bd62b5e56f47ecf779788d3668bc73d02))


### Bug Fixes

* **bootstrap:** create skill dirs before linking and keep target outside git repos ([208a74c](https://github.com/smorinlabs/py-launch-blueprint/commit/208a74c27b6cc4064492fe6e6860764738c9569e))

## [4.1.0](https://github.com/smorinlabs/py-launch-blueprint/compare/v4.0.1...v4.1.0) (2026-11-24)


### Features

* **ci:** weekly-audit response loop, link repair, and triage bot ([2231626](https://github.com/smorinlabs/py-launch-blueprint/commit/22316269c8f330a97fd1457ee2aadf74cc642f42))


### Bug Fixes

* **ci:** answer review round 2 (zip logs, overrides, typing, landing link) ([8fe31e7](https://github.com/smorinlabs/py-launch-blueprint/commit/8fe31e755ffda5c195d5ba343f9c108a0485f0cc))
* **ci:** decode audit job logs as plaintext ([66c673f](https://github.com/smorinlabs/py-launch-blueprint/commit/66c673fa07c98012f8bed7c82606864273892c93))
* **ci:** harden triage bot per review (CLI runner, gates, SSRF guard) ([9af5d60](https://github.com/smorinlabs/py-launch-blueprint/commit/9af5d603340b00d61b4a5bdfb8c1edae80881b32))
* **ci:** inline Muse credential reference in triage config ([857ead6](https://github.com/smorinlabs/py-launch-blueprint/commit/857ead6c7649c49b03ff599ccea151a613c884d1))
* **ci:** read the whole diff stream in the changes detector ([04a345d](https://github.com/smorinlabs/py-launch-blueprint/commit/04a345de6f0ac53c9f84f4ceaa3fb2bcb508e14d))
* **ci:** refuse audit-triage replays of pre-contributor snapshots ([d3163bd](https://github.com/smorinlabs/py-launch-blueprint/commit/d3163bddd894ba468eb76ab16315d3c9c0412ed7))
* **ci:** run audit-triage on the muse-spark-1.3-contributor model ([a929876](https://github.com/smorinlabs/py-launch-blueprint/commit/a929876b147c96e3e9706380f20fb7174ca6ffb0))
* **ci:** use rest api for audit triage pr creation ([b3b6a08](https://github.com/smorinlabs/py-launch-blueprint/commit/b3b6a0874dab03b72805c0ee3115c7665b5949de))
* **deps:** pair fastapi with compatible pagination ([4ebd7ae](https://github.com/smorinlabs/py-launch-blueprint/commit/4ebd7aebdd035a05e9a4583624a21daaed55e018))
* **docs:** raise linkcheck_retries to ride out connection-reset bursts ([2c88c5e](https://github.com/smorinlabs/py-launch-blueprint/commit/2c88c5ed197254e2563e25ea243be10f77ff1984))
* **press:** give generated projects their own security policy ([e473b90](https://github.com/smorinlabs/py-launch-blueprint/commit/e473b9077c15ba85049e98265065b1d4366690ed))
* read the container config digest from current buildx metadata ([e170500](https://github.com/smorinlabs/py-launch-blueprint/commit/e170500ea1f5c26ef69f9c9c20917c14b74b3903))
* **release:** keep whitespace-distinct patches and re-lands of dropped copies ([403f18c](https://github.com/smorinlabs/py-launch-blueprint/commit/403f18c54096f32ddee577e3fe2a573558a7bfc3))
* **release:** list a patch once when it lands through two merge paths ([3b66650](https://github.com/smorinlabs/py-launch-blueprint/commit/3b66650d932307c439716ea03f68ce64e77cd372))
* remove the template logo artwork in a press ([772ff3d](https://github.com/smorinlabs/py-launch-blueprint/commit/772ff3d6c500e4a9546ea8dd9fe84ef08c2d1eef))
* run the ci format check in just check ([1c5f810](https://github.com/smorinlabs/py-launch-blueprint/commit/1c5f810aacfcb71bbf03a29ab1c28874beb7a306)), refs [#601](https://github.com/smorinlabs/py-launch-blueprint/issues/601)
* run the ci lint scope in just check ([a861500](https://github.com/smorinlabs/py-launch-blueprint/commit/a86150097924bd861ab1879362c4faabf00107f8)), refs [#601](https://github.com/smorinlabs/py-launch-blueprint/issues/601)
* skip syrupy snapshots in codespell ([f3fbfc9](https://github.com/smorinlabs/py-launch-blueprint/commit/f3fbfc9d1de067bf1278b34f9b7b1086728bf23c)), refs [#599](https://github.com/smorinlabs/py-launch-blueprint/issues/599)
* use the project-harness bullet index in projects.md ([5cf22cf](https://github.com/smorinlabs/py-launch-blueprint/commit/5cf22cfc8ce5cea23326b8ac609fbfa3bb6c9d83)), refs [#600](https://github.com/smorinlabs/py-launch-blueprint/issues/600)
* **web:** keep fastapi native telemetry off unless otel is enabled ([882f37e](https://github.com/smorinlabs/py-launch-blueprint/commit/882f37ea5789b0d7c5f10ac69fca43ed09aba5b2))


### Performance Improvements

* **just:** run the check gate in parallel and split the release tests ([adfc36a](https://github.com/smorinlabs/py-launch-blueprint/commit/adfc36a056854ef51aed2eb2c630b29846229966))


### Dependencies

* **deps-dev:** bump hypothesis from 6.156.6 to 6.168.0 ([5f75dc5](https://github.com/smorinlabs/py-launch-blueprint/commit/5f75dc5a9a85efe3c73930f7ec33eacaf8b164b8))
* **deps-dev:** bump hypothesis from 6.168.0 to 6.168.1 ([48ac3a2](https://github.com/smorinlabs/py-launch-blueprint/commit/48ac3a241643f9596e3c51f692d38264adbbcb3d))
* **deps-dev:** bump hypothesis from 6.168.1 to 6.168.3 ([a568045](https://github.com/smorinlabs/py-launch-blueprint/commit/a568045dfcaa6035c973357a9fa3866b54604fd5))
* **deps-dev:** bump import-linter from 2.13 to 2.15 ([6f648d5](https://github.com/smorinlabs/py-launch-blueprint/commit/6f648d57c3723ad32bde8cbf53f84ebfdaf0e368))
* **deps-dev:** bump release-please from 17.6.0 to 17.11.2 ([cfc2d4d](https://github.com/smorinlabs/py-launch-blueprint/commit/cfc2d4dbd499c56acf78d1a422df0462c914eef9))
* **deps-dev:** bump responses from 0.26.2 to 0.26.3 ([d3e24f9](https://github.com/smorinlabs/py-launch-blueprint/commit/d3e24f921d2726ec4ea0dce31989e47d6d77ed81))
* **deps-dev:** bump schemathesis from 4.21.5 to 4.32.2 ([ab74a98](https://github.com/smorinlabs/py-launch-blueprint/commit/ab74a98deba922fd9e92c444fce7df80b2aa2c0f))
* **deps-dev:** bump sphinx-autodoc-typehints from 3.13.0 to 3.13.8 ([6caf573](https://github.com/smorinlabs/py-launch-blueprint/commit/6caf57303443f574e7d494034b3c7df7f8d41790))
* **deps-dev:** bump syrupy from 6.0.0 to 6.1.1 in the test group ([aa02607](https://github.com/smorinlabs/py-launch-blueprint/commit/aa026074854344998a75738c5ea03084d5b6d2ba))
* **deps-dev:** bump tach from 0.35.0 to 0.35.1 ([d17e0ff](https://github.com/smorinlabs/py-launch-blueprint/commit/d17e0ff080c051f512b99f76c954a1d0bb0d422a))
* **deps-dev:** bump tach from 0.35.1 to 0.35.3 ([b796b1d](https://github.com/smorinlabs/py-launch-blueprint/commit/b796b1d673c87cad55ff303548effbc0ce62f280))
* **deps-dev:** bump the lint-and-format group across 1 directory with 3 updates ([36e5e1d](https://github.com/smorinlabs/py-launch-blueprint/commit/36e5e1d0d581904ce61873d5d71fbaa382113603))
* **deps-dev:** bump the lint-and-format group across 1 directory with 3 updates ([ba9cdb6](https://github.com/smorinlabs/py-launch-blueprint/commit/ba9cdb637a18a1661d7fe5b5badfab6c981c77eb))
* **deps-dev:** bump the lint-and-format group across 1 directory with 4 updates ([17d2ef7](https://github.com/smorinlabs/py-launch-blueprint/commit/17d2ef747af13186ccb085ef4278018b618eb0b2))
* **deps-dev:** bump the lint-and-format group with 2 updates ([9420207](https://github.com/smorinlabs/py-launch-blueprint/commit/94202073b3b1ced90254205b58371accbfb9d912))
* **deps-dev:** bump the lint-and-format group with 2 updates ([11a05db](https://github.com/smorinlabs/py-launch-blueprint/commit/11a05db37ad42e568c4f0621d336936609622e66))
* **deps-dev:** bump the test group across 1 directory with 2 updates ([ff9a776](https://github.com/smorinlabs/py-launch-blueprint/commit/ff9a776c67536cce58bb1aee40f0850fab03cb15))
* **deps-dev:** bump twine in the dev-tools group across 1 directory ([cd69b43](https://github.com/smorinlabs/py-launch-blueprint/commit/cd69b43e8dd2cbb22c619e587e75b0f25510cf45))
* **deps:** bump anyio from 4.13.0 to 4.14.2 ([8a74007](https://github.com/smorinlabs/py-launch-blueprint/commit/8a7400764c4565b5fd820958b332bc557697db49))
* **deps:** bump certifi from 2026.5.20 to 2026.10.19 ([f5d10c0](https://github.com/smorinlabs/py-launch-blueprint/commit/f5d10c0c26336c6291df6dcc811370cb07d1d0fc))
* **deps:** bump fastapi from 0.136.3 to 0.141.1 ([b11113b](https://github.com/smorinlabs/py-launch-blueprint/commit/b11113bd9532ba9cddf9c668d2f87e4fcdace842))
* **deps:** bump fastapi from 0.141.1 to 0.165.0 ([e290010](https://github.com/smorinlabs/py-launch-blueprint/commit/e2900101796a005b7138f5b3b44af6dee3cbd93c))
* **deps:** bump filelock from 3.29.3 to 4.2.1 ([bd15580](https://github.com/smorinlabs/py-launch-blueprint/commit/bd155806adf6d67fe787f94801ea6b2b7e06af12))
* **deps:** bump gitpython from 3.1.62 to 3.2.1 ([3892f4b](https://github.com/smorinlabs/py-launch-blueprint/commit/3892f4bce3d6b6aaf7a347177090122804a486a3))
* **deps:** bump graphql-core from 3.2.11 to 3.2.12 ([afa5c65](https://github.com/smorinlabs/py-launch-blueprint/commit/afa5c65cf19537278a922e06fdfa4333580f358c))
* **deps:** bump msgpack from 1.2.1 to 1.2.3 ([f7840ee](https://github.com/smorinlabs/py-launch-blueprint/commit/f7840eeb9b5af5bc3373a774857ad7103d042564))
* **deps:** bump opentelemetry-api from 1.45.0 to 1.45.1 ([dbdf803](https://github.com/smorinlabs/py-launch-blueprint/commit/dbdf8037b8f13450d76b22f00fa660a61c27fdc8))
* **deps:** bump opentelemetry-api from 1.45.1 to 1.45.2 ([70dffe8](https://github.com/smorinlabs/py-launch-blueprint/commit/70dffe81e547726a3d96da0509d5361a49d1fa8c))
* **deps:** bump opentelemetry-instrumentation-fastapi ([c0686ca](https://github.com/smorinlabs/py-launch-blueprint/commit/c0686ca0b9f1ca604063ecd12885a188bae821d8))
* **deps:** bump prometheus-fastapi-instrumentator from 8.0.2 to 8.1.0 ([6fc0f38](https://github.com/smorinlabs/py-launch-blueprint/commit/6fc0f38416e041cf8b8304dee5bb7a397b4583de))
* **deps:** bump pydantic-settings from 2.14.2 to 2.15.0 ([f575c17](https://github.com/smorinlabs/py-launch-blueprint/commit/f575c17e87f83d3069d04dde1edb2eab2151f889))
* **deps:** bump soupsieve from 2.8.4 to 2.9 ([9929ecf](https://github.com/smorinlabs/py-launch-blueprint/commit/9929ecf815682756d1d5754e89408d198feaa2f4))
* **deps:** bump soupsieve from 2.9 to 4.0 ([70901c5](https://github.com/smorinlabs/py-launch-blueprint/commit/70901c50d50f51c2f32d6a679a42ae292840ee03))
* **deps:** bump the github-actions group across 1 directory with 3 updates ([b2ef0f0](https://github.com/smorinlabs/py-launch-blueprint/commit/b2ef0f045a73204250001dccf52a4cb1ba6f0cd8))
* **deps:** bump the github-actions group across 1 directory with 3 updates ([2d3f303](https://github.com/smorinlabs/py-launch-blueprint/commit/2d3f303b9b3ba9772c1817313163defacb08cf60))
* **deps:** bump the github-actions group across 1 directory with 3 updates ([bc979f7](https://github.com/smorinlabs/py-launch-blueprint/commit/bc979f7db49b8a858856340c8c1f83cf5e92f2d4))
* **deps:** bump the github-actions group with 3 updates ([822c591](https://github.com/smorinlabs/py-launch-blueprint/commit/822c591efa8c4fa109306b99193e69988462d9b3))
* **deps:** bump the github-actions group with 3 updates ([a130b46](https://github.com/smorinlabs/py-launch-blueprint/commit/a130b465ef498147c8fa19a80d02f71c9e6a543c))
* **deps:** bump the runtime group across 1 directory with 2 updates ([937b179](https://github.com/smorinlabs/py-launch-blueprint/commit/937b179c97841320cb07795f04b55db2c0ba01e5))
* **deps:** bump the runtime group across 1 directory with 2 updates ([3791e49](https://github.com/smorinlabs/py-launch-blueprint/commit/3791e49077c83b67d4fbfaa633656925bddb06b2))
* **deps:** bump urllib3 from 2.7.0 to 2.8.0 ([20016ef](https://github.com/smorinlabs/py-launch-blueprint/commit/20016ef98e6b71918ec8fc4fc3cb6adbc863289c))
* **deps:** bump werkzeug from 3.1.8 to 3.1.9 ([6dae81a](https://github.com/smorinlabs/py-launch-blueprint/commit/6dae81af4a9cc8ae3edead1ee5e4d49fe8cfac1b))
* **deps:** complete release-please 17.11.2 update ([aa5d701](https://github.com/smorinlabs/py-launch-blueprint/commit/aa5d70154d492a2ac19faaa1bf20cdd01629195a))

## [4.0.1](https://github.com/smorinlabs/py-launch-blueprint/compare/v4.0.0...v4.0.1) (2026-09-15)


### Bug Fixes

* **release:** plan against releases awaiting publication ([833a2fa](https://github.com/smorinlabs/py-launch-blueprint/commit/833a2fa8d7276ad950e1a81a40f9122d9fd7187c))

## [4.0.0](https://github.com/smorinlabs/py-launch-blueprint/compare/v3.0.0...v4.0.0) (2026-09-15)


### ⚠ BREAKING CHANGES

* **bootstrap:** adopt template-press 4.1 and python 3.13

### Features

* **bootstrap:** adopt template-press 4.1 and python 3.13 ([c934757](https://github.com/smorinlabs/py-launch-blueprint/commit/c9347573bdee6c7bf0fa3e46a3619c985181a753))


### Bug Fixes

* **bootstrap:** apply credential and generated project defaults ([c9992cb](https://github.com/smorinlabs/py-launch-blueprint/commit/c9992cb56c20e022193b856bc33c455a57dbaf95))
* **bootstrap:** enforce locked setup and resolve review findings ([2b5ba26](https://github.com/smorinlabs/py-launch-blueprint/commit/2b5ba26a5f52e623f5309947b3b6d49282b5e544))
* **bootstrap:** replace generated tutorial and validate release config ([7af9e0d](https://github.com/smorinlabs/py-launch-blueprint/commit/7af9e0d09c3debc5636e1928b6363abdb9222401))
* **bootstrap:** replace retired guide with application provenance ([d0f8f8a](https://github.com/smorinlabs/py-launch-blueprint/commit/d0f8f8a5c527087da603547e55e73e03b31ed231))
* **contributors:** keep generated guidance and helper usable ([6c85a57](https://github.com/smorinlabs/py-launch-blueprint/commit/6c85a57ab47174aaaa9a3bdb71e3615c1a6d9352))
* **release:** bind discovery to the source ancestry ([fefc93d](https://github.com/smorinlabs/py-launch-blueprint/commit/fefc93d203490aa08e5e3783205d34d357689d34))
* **release:** generate complete notes from unreleased commits ([43728c9](https://github.com/smorinlabs/py-launch-blueprint/commit/43728c9da3d726319b949985b758e3ec272f4a32))
* **release:** guard overflow writes and stabilize integration tests ([f633767](https://github.com/smorinlabs/py-launch-blueprint/commit/f6337671db245df68cc8142d6e83f9e36f008c88))
* **web:** preserve included route prefixes in access logs ([5be7139](https://github.com/smorinlabs/py-launch-blueprint/commit/5be7139661410e599f260d65eaef5d2e1c1d5998))


### Dependencies

* **deps:** update gitpython for security fixes ([37b1199](https://github.com/smorinlabs/py-launch-blueprint/commit/37b11998e375096748eafa2c15e1f7059c971721))

## [3.0.0](https://github.com/smorinlabs/py-launch-blueprint/compare/v2.4.2...v3.0.0) (2026-09-11)


### ⚠ BREAKING CHANGES

* retire the embedded init engine

### Features

* **ci:** publish stable release containers to ghcr ([a680cd1](https://github.com/smorinlabs/py-launch-blueprint/commit/a680cd1e13a879169b6b26351a2af8e7429ceaff))
* **guard:** relocate fork guard to scripts with receipt-era conditions ([4f3a10a](https://github.com/smorinlabs/py-launch-blueprint/commit/4f3a10a06d1e442da3d095be2396ba81fab61e3f))
* **press:** add bun.lock regeneration scripts for declared rules ([f200e01](https://github.com/smorinlabs/py-launch-blueprint/commit/f200e018e23389d1b267492afc1c4282f627f02e))
* **press:** declare rules — substring mode, regenerate, reset ([fb7ecda](https://github.com/smorinlabs/py-launch-blueprint/commit/fb7ecda98634ff0259c041998b5afa0edc6574f8))
* **press:** declare source identity for external press ([8461389](https://github.com/smorinlabs/py-launch-blueprint/commit/84613893f46ab827a9ce7496dd882cc9249644b7))
* **press:** v3.6.0 config — boundary scan, snapshot regeneration, fork removals ([7a1668d](https://github.com/smorinlabs/py-launch-blueprint/commit/7a1668d0fa639ae4dd6857b3c7c90e599bc76622))
* retire the embedded init engine ([3a11108](https://github.com/smorinlabs/py-launch-blueprint/commit/3a11108ca9ab4254ec6f3463dbd644ef75724338))


### Bug Fixes

* **ci:** exclude internal repositories ([7161d85](https://github.com/smorinlabs/py-launch-blueprint/commit/7161d858203648a348c3cf04ced9368479878577))
* **ci:** provision container publisher runtime explicitly ([27d3f20](https://github.com/smorinlabs/py-launch-blueprint/commit/27d3f2036741247552f642ffa0f84c8fd9452da8))
* **ci:** reject a committed press receipt in the marker-absence check ([91bf56c](https://github.com/smorinlabs/py-launch-blueprint/commit/91bf56c76c419bbd225a46caa74776260ce7e854))
* **ci:** remove runner cli dependency ([7bb296c](https://github.com/smorinlabs/py-launch-blueprint/commit/7bb296ccd92a64082f0125d59459640a78c86855))
* **ci:** use trigger-independent visibility ([2f38073](https://github.com/smorinlabs/py-launch-blueprint/commit/2f380733f51a349185cedfe0d71731a922d0ce0f))
* **guard:** accept a press receipt as an initialized marker ([62cb439](https://github.com/smorinlabs/py-launch-blueprint/commit/62cb4397da3b5cd805959aa3bbe07c2bc4b8ec7c))
* **hooks:** invoke commitlint by explicit path, not a resolvable name ([35395a1](https://github.com/smorinlabs/py-launch-blueprint/commit/35395a11a18e10aa804870617bc6acef02c55ac1))
* **hooks:** run commitlint from node_modules, not bunx or a global shim ([b6b3b32](https://github.com/smorinlabs/py-launch-blueprint/commit/b6b3b3264edab444254b647cb33e59d25218f3ad))
* **hooks:** run commitlint through Bun, which is the only runtime provisioned ([8019bfe](https://github.com/smorinlabs/py-launch-blueprint/commit/8019bfe8f4761bf69b7a7dbd120a6208a667eef6))
* **hooks:** run commitlint via the mise pin instead of unpinned bunx ([4a1d000](https://github.com/smorinlabs/py-launch-blueprint/commit/4a1d00016428bb8159d0d8863e3c5268010bfc56))
* **press:** fail loud on undeletable bun.lock; annotate blueprint-only spec link ([21b9274](https://github.com/smorinlabs/py-launch-blueprint/commit/21b927425dfe8739e58cdc66e7ea9233b6073b02))
* **press:** fork-safe runner, locked press deps, complete doc cutover ([ff12511](https://github.com/smorinlabs/py-launch-blueprint/commit/ff1251116ba512cecb298c7862ef7aa9e27309ed))
* **press:** identity-free fork workflow, legacy removal parity, bun precondition ([fa3b98d](https://github.com/smorinlabs/py-launch-blueprint/commit/fa3b98d2b153194aa866921bc1fcacf0a5f724ef))
* **press:** receipt-aware pre-push gates; identity-free control comments ([b455003](https://github.com/smorinlabs/py-launch-blueprint/commit/b45500359d2176afaeb0ff62eaa0d6cc5cd29afa))
* **press:** remove the contributors meta-test with its workflow ([9744ebc](https://github.com/smorinlabs/py-launch-blueprint/commit/9744ebc5ac7d6da7929cc2009a04589ac9e511e4))
* **release:** scope uv.lock updater ([1567113](https://github.com/smorinlabs/py-launch-blueprint/commit/15671136436e46055b4ba3e2a0da837831b3d0c5))
* **release:** target editable lock package ([41d3367](https://github.com/smorinlabs/py-launch-blueprint/commit/41d3367254726539dd1296fe12c375b90f35b738))
* **release:** update uv.lock atomically ([0a3a657](https://github.com/smorinlabs/py-launch-blueprint/commit/0a3a6578db43621d885828a4744a952a84324448))


### Dependencies

* **deps-dev:** bump hypothesis from 6.155.2 to 6.156.6 ([fbc74f5](https://github.com/smorinlabs/py-launch-blueprint/commit/fbc74f5395fc8b9e7f24c842d0192f5a20bf4ee0))
* **deps-dev:** bump import-linter from 2.11 to 2.13 ([4ac4758](https://github.com/smorinlabs/py-launch-blueprint/commit/4ac47588f506dba1fbb97a7720c0311bbc986bef))
* **deps-dev:** bump responses from 0.26.1 to 0.26.2 ([988d20e](https://github.com/smorinlabs/py-launch-blueprint/commit/988d20ed7360538096586dc4882f5640fa842102))
* **deps-dev:** bump sphinx-autodoc-typehints from 3.10.2 to 3.13.0 ([8116d44](https://github.com/smorinlabs/py-launch-blueprint/commit/8116d440f98809d8763a1043be1213645492a9b9))
* **deps-dev:** bump the lint-and-format group across 1 directory with 5 updates ([8ef7436](https://github.com/smorinlabs/py-launch-blueprint/commit/8ef74367ad630ed5828620bc683898cfd20a7d16))
* **deps:** bump anthropics/claude-code-action ([950762f](https://github.com/smorinlabs/py-launch-blueprint/commit/950762fe4b2d4ede02fc4bb70207b583154391be))
* **deps:** bump cryptography from 48.0.1 to 50.0.0 ([82b7627](https://github.com/smorinlabs/py-launch-blueprint/commit/82b76276e298304da1e01ad074ebdfd24339c4e1))
* **deps:** bump gitpython from 3.1.50 to 3.1.58 ([078ec32](https://github.com/smorinlabs/py-launch-blueprint/commit/078ec3236d799497a46e727a2f640ae462f91a70))
* **deps:** bump opentelemetry-exporter-otlp from 1.42.1 to 1.43.0 ([110d354](https://github.com/smorinlabs/py-launch-blueprint/commit/110d354a41a11b3d12c684ee4e035260259421a5))
* **deps:** bump opentelemetry-sdk from 1.43.0 to 1.44.0 ([0652535](https://github.com/smorinlabs/py-launch-blueprint/commit/06525350f676ceac9d52f532b9d94b2cdb9394e2))
* **deps:** bump pip from 26.1.2 to 26.2 ([29642c8](https://github.com/smorinlabs/py-launch-blueprint/commit/29642c899f8ea02b1032b548bd2c2edc2db3e825))
* **deps:** bump slowapi from 0.1.9 to 0.1.10 ([db9a6d6](https://github.com/smorinlabs/py-launch-blueprint/commit/db9a6d6452d345f3de357fd7a3841aed6e9afadd))
* **deps:** bump soupsieve from 2.8.3 to 2.8.4 ([5668e6f](https://github.com/smorinlabs/py-launch-blueprint/commit/5668e6fc85cf04ce117d97b2a91f5d32d6cf9cb1))
* **deps:** bump the github-actions group across 1 directory with 5 updates ([530731a](https://github.com/smorinlabs/py-launch-blueprint/commit/530731a6b522dd192187ce8b779ce26ab6c2f135))

## [2.4.2](https://github.com/smorinlabs/py-launch-blueprint/compare/v2.4.1...v2.4.2) (2026-07-21)


### Bug Fixes

* **adapters:** narrow workspace leniency and scope gid coercion per field ([e8fb025](https://github.com/smorinlabs/py-launch-blueprint/commit/e8fb025760fa3e54645ff16f558071bf8e74db77))
* **adapters:** validate py-api responses at the boundary ([367b06d](https://github.com/smorinlabs/py-launch-blueprint/commit/367b06d873bfb8012966ddcecaee8a92a5bec9c7))
* **adapters:** validate py-api responses at the boundary ([#483](https://github.com/smorinlabs/py-launch-blueprint/issues/483)) ([b44457b](https://github.com/smorinlabs/py-launch-blueprint/commit/b44457bea91e4ca8ed5f3e5378df030ed030a8b4))
* do not report a CodeRabbit rate limit as a commit-status failure ([3aadc24](https://github.com/smorinlabs/py-launch-blueprint/commit/3aadc24961da21bd9e0776aaa5e7797ea4f3c124))
* stop reporting CodeRabbit rate limits as commit-status failures ([a4b013a](https://github.com/smorinlabs/py-launch-blueprint/commit/a4b013a438b0aac4f3df5032e4c70438b9eb4498))


### Refactor

* **types:** name idempotency tuples, make OutputMode dispatch exhaustive ([6e44ab3](https://github.com/smorinlabs/py-launch-blueprint/commit/6e44ab31ef9c51bd48d980745714e58515773511))
* **types:** name idempotency tuples, make OutputMode dispatch exhaustive ([#482](https://github.com/smorinlabs/py-launch-blueprint/issues/482)) ([ce19818](https://github.com/smorinlabs/py-launch-blueprint/commit/ce1981804832708c241dc36e295d33c0c1c16400))

## [2.4.1](https://github.com/smorinlabs/py-launch-blueprint/compare/v2.4.0...v2.4.1) (2026-07-19)


### Refactor

* remove dead cocogitto recipes and references ([#468](https://github.com/smorinlabs/py-launch-blueprint/issues/468)) ([d8dd5e6](https://github.com/smorinlabs/py-launch-blueprint/commit/d8dd5e69c614451870429c666884a6344de61f12))
* **types:** type-precision uplevel + ty 0.0.61 enforcement ([#479](https://github.com/smorinlabs/py-launch-blueprint/issues/479)) ([2433582](https://github.com/smorinlabs/py-launch-blueprint/commit/243358280b466b856aa1ebf0af328e88772b4aa1))

## [2.4.0](https://github.com/smorinlabs/py-launch-blueprint/compare/v2.3.0...v2.4.0) (2026-06-17)


### Features

* **codex:** add astral plugin adapter ([#448](https://github.com/smorinlabs/py-launch-blueprint/issues/448)) ([2339650](https://github.com/smorinlabs/py-launch-blueprint/commit/2339650c8abebf405760c9ffe9ca2ab8ecc38a21))

## [2.3.0](https://github.com/smorinlabs/py-launch-blueprint/compare/v2.2.0...v2.3.0) (2026-06-16)


### Features

* **lsp:** enable official astral ty language server for claude code ([33dc9db](https://github.com/smorinlabs/py-launch-blueprint/commit/33dc9db31d32a160d1753e168af65a20e4a6b148))
* **lsp:** enable official Astral ty language server for Claude Code ([#444](https://github.com/smorinlabs/py-launch-blueprint/issues/444)) ([33dc9db](https://github.com/smorinlabs/py-launch-blueprint/commit/33dc9db31d32a160d1753e168af65a20e4a6b148))


### Bug Fixes

* **deps:** bump starlette 1.1.0 -&gt; 1.3.1 (CVE-2026-54283, CVE-2026-54282) ([09e03ad](https://github.com/smorinlabs/py-launch-blueprint/commit/09e03ad773fc0244552d6da583a3f15689eac7e9))
* **deps:** bump starlette 1.1.0 → 1.3.1 (CVE-2026-54283, CVE-2026-54282) ([#445](https://github.com/smorinlabs/py-launch-blueprint/issues/445)) ([09e03ad](https://github.com/smorinlabs/py-launch-blueprint/commit/09e03ad773fc0244552d6da583a3f15689eac7e9))
* **projects:** address PR review — 404 not-found, distinct error codes, adapter parity ([a384a46](https://github.com/smorinlabs/py-launch-blueprint/commit/a384a462f5cad4e307eef4c8560a329f41ded91d))
* **web:** do not relay upstream error text in problem detail (SEC-4) ([30d59ce](https://github.com/smorinlabs/py-launch-blueprint/commit/30d59cea547e36e5ec099c42edc223b618c3b3ec))


### Refactor

* **core:** split projects service into ports + adapters with import-linter enforcement ([342fc02](https://github.com/smorinlabs/py-launch-blueprint/commit/342fc02de3c0c4da3538d54298642bd69302573e))

## [2.2.0](https://github.com/smorinlabs/py-launch-blueprint/compare/v2.1.1...v2.2.0) (2026-06-14)


### Features

* **prototype:** template-press post-init TUI interview skeleton ([32b1d27](https://github.com/smorinlabs/py-launch-blueprint/commit/32b1d27caf28077621955086c333bea5e59de559))


### Bug Fixes

* **init:** dogfood-driven blueprint fixes for clean generated repos ([00e59f5](https://github.com/smorinlabs/py-launch-blueprint/commit/00e59f549b47eaa2a4e562c28f33b21754aca3ed))
* **init:** make bun.lock regen cross-platform via python ([d5bbe08](https://github.com/smorinlabs/py-launch-blueprint/commit/d5bbe0812d9cdcb5c520f8c5d0df6a7e98d0ad1c))
* **lefthook:** correct marker-gate comment and wrap long run lines ([55dadad](https://github.com/smorinlabs/py-launch-blueprint/commit/55dadad6b70ea915f10221203d84e2a612d38c80))


### Refactor

* **prototypes:** type interview constants, drop redundant map entry ([6a92716](https://github.com/smorinlabs/py-launch-blueprint/commit/6a927163a75e624f6c977b1c35006cd8bd3de039))

## [2.1.1](https://github.com/smorinlabs/py-launch-blueprint/compare/v2.1.0...v2.1.1) (2026-06-12)


### Bug Fixes

* add PyPI fallback for just installation and fix CI skip paths ([#424](https://github.com/smorinlabs/py-launch-blueprint/issues/424)) ([cb983c0](https://github.com/smorinlabs/py-launch-blueprint/commit/cb983c0b453841c6f25fbea5fb39079dbdd1ccbd))
* **web:** log route=None for unmatched requests; clarify re-raise comment ([fb611be](https://github.com/smorinlabs/py-launch-blueprint/commit/fb611be28fcb62aed2887c79a9e6dba0fd1d6a38))

## [2.1.0](https://github.com/smorinlabs/py-launch-blueprint/compare/v2.0.1...v2.1.0) (2026-06-12)


### Features

* **cli:** error codes with hints, did-you-mean, pager, config init, doctor --bundle ([cee5ef5](https://github.com/smorinlabs/py-launch-blueprint/commit/cee5ef55b8e9bf5a43e0c3d0d6f1d0062ffc2734))
* **cli:** universal CLI polish — error codes, did-you-mean, pager, config init, doctor --bundle, windows paths, llms.txt ([#400](https://github.com/smorinlabs/py-launch-blueprint/issues/400)) ([9ef4271](https://github.com/smorinlabs/py-launch-blueprint/commit/9ef427117353dac3d7499bd1c9e4b88463d1b92f))
* **core:** windows-native default paths and windows ci matrix ([656e803](https://github.com/smorinlabs/py-launch-blueprint/commit/656e8039af185f51b4498b149f32e3e4828cea04))
* **env:** add mise and flox as first-class dev environments ([#403](https://github.com/smorinlabs/py-launch-blueprint/issues/403)) ([55a1bf6](https://github.com/smorinlabs/py-launch-blueprint/commit/55a1bf69b4cb88de6e6a02f2d61f46d108e96ed0))
* **setup:** two-level setup — make bootstrap (level 1) + just setup (level 2) ([#405](https://github.com/smorinlabs/py-launch-blueprint/issues/405)) ([6e268f6](https://github.com/smorinlabs/py-launch-blueprint/commit/6e268f6d549ae13e085346e8d608a163c67d1704))
* **web:** add fastapi service skeleton behind the web extra ([#395](https://github.com/smorinlabs/py-launch-blueprint/issues/395)) ([cdd6e26](https://github.com/smorinlabs/py-launch-blueprint/commit/cdd6e2685280d0977d7e812557cf08a141e5e758))
* **web:** bake in rest api best practices (contract, config, observability) ([#399](https://github.com/smorinlabs/py-launch-blueprint/issues/399)) ([90d1a8b](https://github.com/smorinlabs/py-launch-blueprint/commit/90d1a8bb027838f2e98f00fe25c5adcbb51cecf4))


### Bug Fixes

* **cli:** address coderabbit review findings ([b9fd146](https://github.com/smorinlabs/py-launch-blueprint/commit/b9fd146e4f74b66997de5ea0d9861421e3adb132))
* **cli:** gate pager on a real tty and keep first-run marker out of json mode ([80284cd](https://github.com/smorinlabs/py-launch-blueprint/commit/80284cd325910eb56913dfd0360b440428b01ff9))
* **deps:** drop unused questionary dep and finish ty cutover ([87219ac](https://github.com/smorinlabs/py-launch-blueprint/commit/87219acd83e15f38479674dfe711eb94b8cb58ed))
* **deps:** drop unused questionary dep and finish ty cutover ([#396](https://github.com/smorinlabs/py-launch-blueprint/issues/396)) ([cfaefd7](https://github.com/smorinlabs/py-launch-blueprint/commit/cfaefd795f3e129a39e0162145217b809eb84ff0))
* **docs:** build docs via uv run --group docs; drop broken docs/Makefile ([#402](https://github.com/smorinlabs/py-launch-blueprint/issues/402)) ([d63834d](https://github.com/smorinlabs/py-launch-blueprint/commit/d63834df91e8e17a972b0a912ad4a057f780ad49))
* gitleaks installer exit-trap crash aborting just setup on fresh machines ([85ddaeb](https://github.com/smorinlabs/py-launch-blueprint/commit/85ddaeb219bbb7421ba778d382408df7625014fa))


### Refactor

* **justfile:** remove legacy pip recipes and go toolchain dependency ([#401](https://github.com/smorinlabs/py-launch-blueprint/issues/401)) ([6ab697a](https://github.com/smorinlabs/py-launch-blueprint/commit/6ab697a6ba95f0d2b4e8372e09347219a35c1a66))
* **skill:** relocate to .claude/skills with codex symlink; de-just the runbook ([#409](https://github.com/smorinlabs/py-launch-blueprint/issues/409)) ([29ef63b](https://github.com/smorinlabs/py-launch-blueprint/commit/29ef63b4ec786788626a583efdda0753c8181f57))

## [2.0.1](https://github.com/smorinlabs/py-launch-blueprint/compare/v2.0.0...v2.0.1) (2026-06-11)


### Bug Fixes

* **test:** guard conftest _git() against running outside the temp sandbox ([#392](https://github.com/smorinlabs/py-launch-blueprint/issues/392)) ([078a01f](https://github.com/smorinlabs/py-launch-blueprint/commit/078a01f60231672db11de35987df7553f51c1328))

## [2.0.0](https://github.com/smorinlabs/py-launch-blueprint/compare/v1.1.7...v2.0.0) (2026-06-11)


### ⚠ BREAKING CHANGES

* **cli:** rename to plbp, layered TOML config, dotted config set (phase 1) ([#378](https://github.com/smorinlabs/py-launch-blueprint/issues/378))

### Features

* **ci:** codecov tokenless OIDC upload ([#365](https://github.com/smorinlabs/py-launch-blueprint/issues/365)) ([2e2b2d8](https://github.com/smorinlabs/py-launch-blueprint/commit/2e2b2d8c2c4e8ae0367df24400cb03c0d1caa070))
* **ci:** codecov tokenless OIDC upload ([#369](https://github.com/smorinlabs/py-launch-blueprint/issues/369)) ([68d54da](https://github.com/smorinlabs/py-launch-blueprint/commit/68d54da3fa0e727b577867a9eb0ac1c46ccb713d))
* **cli:** add doctor, config set, and a mutation safety pattern ([9376065](https://github.com/smorinlabs/py-launch-blueprint/commit/93760650c262a5e6dd25effa5736085bd394a274))
* **cli:** add gh-style pylb CLI with core library layer ([fda272d](https://github.com/smorinlabs/py-launch-blueprint/commit/fda272d756ed26cb601e68d7656e15ac608e5a8d))
* **cli:** dual-sink logging with rotating file sink (phase 3) ([#380](https://github.com/smorinlabs/py-launch-blueprint/issues/380)) ([7a6eab9](https://github.com/smorinlabs/py-launch-blueprint/commit/7a6eab9083a86eb6ada69fb1a802e98f900ca678))
* **cli:** gh-style pylb CLI with core library layer + structured logging ([#374](https://github.com/smorinlabs/py-launch-blueprint/issues/374)) ([6922305](https://github.com/smorinlabs/py-launch-blueprint/commit/6922305299b6a184666b8fce703247b360038bdc))
* **cli:** output-file, color precedence, format-from-config (phase 2) ([#379](https://github.com/smorinlabs/py-launch-blueprint/issues/379)) ([8cc36d7](https://github.com/smorinlabs/py-launch-blueprint/commit/8cc36d7f4fb5fa87d9d86edba2b49bb6b0c3deaf))
* **cli:** rename to plbp, layered TOML config, dotted config set (phase 1) ([#378](https://github.com/smorinlabs/py-launch-blueprint/issues/378)) ([03db3f5](https://github.com/smorinlabs/py-launch-blueprint/commit/03db3f505febe5db21d50680dd57da581142b721))
* **config:** xdg-compliant toml config; fix init rebrand completeness ([2ee9cea](https://github.com/smorinlabs/py-launch-blueprint/commit/2ee9ceac57eefe09640f87c88ed663978f2571d6))
* **init:** per-field drift coverage + derive non-contract internals (P01) ([#389](https://github.com/smorinlabs/py-launch-blueprint/issues/389)) ([b85c0af](https://github.com/smorinlabs/py-launch-blueprint/commit/b85c0af937a9b810b1e85933aea1cd25d42f0c46))
* **init:** rebrand the app short name via new app_name identity ([#381](https://github.com/smorinlabs/py-launch-blueprint/issues/381)) ([397cdab](https://github.com/smorinlabs/py-launch-blueprint/commit/397cdab52c14437c2071191c2c287625bc1166c0))
* **init:** reset CHANGELOG.md to a stub on init (fix the release-blocking leak) ([#391](https://github.com/smorinlabs/py-launch-blueprint/issues/391)) ([3dc7057](https://github.com/smorinlabs/py-launch-blueprint/commit/3dc70571ae011c8d27b0f7c185f2bc72dea2cda4))
* **init:** reset CHANGELOG.md to a stub on init instead of rewriting it ([3dc7057](https://github.com/smorinlabs/py-launch-blueprint/commit/3dc70571ae011c8d27b0f7c185f2bc72dea2cda4))


### Bug Fixes

* **dev:** repair broken local lefthook hooks (commitlint, editorconfig-checker, init-tests) ([#372](https://github.com/smorinlabs/py-launch-blueprint/issues/372)) ([16caf01](https://github.com/smorinlabs/py-launch-blueprint/commit/16caf014c070450e44e9f4052c3539f59e82ff70))
* **init:** iter_repo_files honors .gitignore via git ls-files ([4f1d848](https://github.com/smorinlabs/py-launch-blueprint/commit/4f1d8485be1132b02bf1feeaadfe31469d513cc3))
* **init:** manifest-drift hook honors .gitignore ([#360](https://github.com/smorinlabs/py-launch-blueprint/issues/360)) ([4f1d848](https://github.com/smorinlabs/py-launch-blueprint/commit/4f1d8485be1132b02bf1feeaadfe31469d513cc3))


### Refactor

* **cli:** single-source vocabularies, honest config-get source, one-parse config set ([#384](https://github.com/smorinlabs/py-launch-blueprint/issues/384)) ([970b42d](https://github.com/smorinlabs/py-launch-blueprint/commit/970b42d66b9cfe88333ab64423eb1e2f3cdf290a))
* remove legacy py-projects CLI and collapse command_name identity ([#388](https://github.com/smorinlabs/py-launch-blueprint/issues/388)) ([f587e48](https://github.com/smorinlabs/py-launch-blueprint/commit/f587e48b41bcf6535ba1b62f348147294911c48d))


### Reverts

* PR [#365](https://github.com/smorinlabs/py-launch-blueprint/issues/365) — restore 152 files wiped by phantom 'initial commit (fixture)' ([#366](https://github.com/smorinlabs/py-launch-blueprint/issues/366)) ([feb0938](https://github.com/smorinlabs/py-launch-blueprint/commit/feb0938b75709b3c3ffff15fe16be1360ed5c3a6))

## [1.1.7](https://github.com/smorinlabs/py-launch-blueprint/compare/v1.1.6...v1.1.7) (2026-06-07)


### Bug Fixes

* **contributors:** restore well-formed CONTRIBUTORS.md ([7cd28b7](https://github.com/smorinlabs/py-launch-blueprint/commit/7cd28b7f13a0e98de38150cc0b914c7475755241))
* **contributors:** restore well-formed CONTRIBUTORS.md ([#361](https://github.com/smorinlabs/py-launch-blueprint/issues/361)) ([82b4a17](https://github.com/smorinlabs/py-launch-blueprint/commit/82b4a177d7c13c81d10d6c02440aade86424ac08))

## [1.1.6](https://github.com/smorinlabs/py-launch-blueprint/compare/v1.1.5...v1.1.6) (2026-06-04)


### Bug Fixes

* **ci:** explicit ref input for flox-baked image build (checkout correct branch) ([aa65c98](https://github.com/smorinlabs/py-launch-blueprint/commit/aa65c984bea1f28628b58a93e413b6c45577bb2c))
* **ci:** use github.repository_owner in flox-baked image ref (init drift) ([a4b07a5](https://github.com/smorinlabs/py-launch-blueprint/commit/a4b07a5308d55acfd2d789aec4d10f12306f01cd))
* **contributors:** restore contributors-please markers in CONTRIBUTORS.md ([bb8afb9](https://github.com/smorinlabs/py-launch-blueprint/commit/bb8afb980cf8b908eee4aef27c22cc8126131748))
* **contributors:** restore CONTRIBUTORS.md markers ([#356](https://github.com/smorinlabs/py-launch-blueprint/issues/356)) ([3402c51](https://github.com/smorinlabs/py-launch-blueprint/commit/3402c5158a3f9385f017550eaecbc1bfb7554254))

## [1.1.5](https://github.com/smorinlabs/py-launch-blueprint/compare/v1.1.4...v1.1.5) (2026-06-04)


### Bug Fixes

* **contributors:** ignore release-please bot in render ([#351](https://github.com/smorinlabs/py-launch-blueprint/issues/351)) ([086bd2f](https://github.com/smorinlabs/py-launch-blueprint/commit/086bd2f4fa07751db38b52b21207434f69699109))
* **contributors:** ignore release-please-smorinlabs[bot] in render ([28e8090](https://github.com/smorinlabs/py-launch-blueprint/commit/28e809095321bfd92f014d157e4bc1ab0042089e))

## [1.1.4](https://github.com/smorinlabs/py-launch-blueprint/compare/v1.1.3...v1.1.4) (2026-06-04)


### Bug Fixes

* **ci:** bracket-notation for use-cache input; restore comma-separated doc (Copilot) ([0f939b1](https://github.com/smorinlabs/py-launch-blueprint/commit/0f939b1828d1a6c5cbda2508679f7b1bdc846e5d))
* **driver:** robust run-id correlation and exclude failed reps ([5b0c9cc](https://github.com/smorinlabs/py-launch-blueprint/commit/5b0c9ccefbd2f0b6c25fc4ed3265809682910b99))

## [1.1.3](https://github.com/smorinlabs/py-launch-blueprint/compare/v1.1.2...v1.1.3) (2026-05-29)


### Bug Fixes

* correct deprecated SpacesAftertabs key in editorconfig-checker config ([09a05b7](https://github.com/smorinlabs/py-launch-blueprint/commit/09a05b70a7e66c2a74cd2e980356bf286f7787ce))

## [1.1.2](https://github.com/smorinlabs/py-launch-blueprint/compare/v1.1.1...v1.1.2) (2026-05-26)


### Bug Fixes

* **contributors:** filter bot identities from CONTRIBUTORS.md ([d895eb6](https://github.com/smorinlabs/py-launch-blueprint/commit/d895eb69efb4964ff3bf23d50b17b5013e71c026))
* **contributors:** filter bot identities from CONTRIBUTORS.md ([#332](https://github.com/smorinlabs/py-launch-blueprint/issues/332)) ([c31c4b0](https://github.com/smorinlabs/py-launch-blueprint/commit/c31c4b0fba0bc5d317d81ad673adab52b0266c9f))

## [1.1.1](https://github.com/smorinlabs/py-launch-blueprint/compare/v1.1.0...v1.1.1) (2026-05-26)


### Performance Improvements

* **ci:** swap taplo install from cargo build to pre-built binary (~40x faster) ([1f58d5a](https://github.com/smorinlabs/py-launch-blueprint/commit/1f58d5a4945df647da032e538c0f3bdf5986dcc7))
* **ci:** swap taplo install from cargo build to pre-built binary (~40x faster) ([#327](https://github.com/smorinlabs/py-launch-blueprint/issues/327)) ([06c0590](https://github.com/smorinlabs/py-launch-blueprint/commit/06c0590e8076139c8b4311d834e801f8b7633882))

## [1.1.0](https://github.com/smorinlabs/py-launch-blueprint/compare/v1.0.0...v1.1.0) (2026-05-26)


### Features

* add .editorconfig (cross-editor baseline) ([45f9eba](https://github.com/smorinlabs/py-launch-blueprint/commit/45f9eba5b8727bb254f5c8ad7f3b037f3f65f8e6))
* add .editorconfig-checker.json (ITM-009) ([ba8da03](https://github.com/smorinlabs/py-launch-blueprint/commit/ba8da03d7e485a2148ee7c1d6dc554cb821f7fe4))
* add .gitleaks.toml secret-scan config (ITM-004) ([39a6fa1](https://github.com/smorinlabs/py-launch-blueprint/commit/39a6fa13d0b4568c14135abb0a77608a20e0d442))
* add .gitleaksignore (ITM-005) ([df94cea](https://github.com/smorinlabs/py-launch-blueprint/commit/df94ceafa305621754dbc31f8f27f48e11e3325c))
* add .yamllint config (ITM-012) ([3f411d4](https://github.com/smorinlabs/py-launch-blueprint/commit/3f411d47f78f8207d2caab0ba12b8a1d43fdfdbc))
* add 'alternatives considered' field to feature-request (itm-076) ([9252d48](https://github.com/smorinlabs/py-launch-blueprint/commit/9252d48657cc370fd47d2dd635f23c7d10e53937))
* add [project.urls] table (ITM-072) ([2d03d22](https://github.com/smorinlabs/py-launch-blueprint/commit/2d03d22a912c8c68c5c9ed9f0d00ecb21abc93dc))
* add [tool.codespell] config (ITM-015) ([2cb3c71](https://github.com/smorinlabs/py-launch-blueprint/commit/2cb3c71eba0920f7b75edd77920d76f819d6cb4a))
* add actionlint workflow (itm-029) ([3611bee](https://github.com/smorinlabs/py-launch-blueprint/commit/3611beebce2d85dc6bd1c8d1fbc69ad77810487f))
* add automated contributors tracking ([7fe17d9](https://github.com/smorinlabs/py-launch-blueprint/commit/7fe17d908996d96e2ef64e26d7fddcdb71f76750))
* add automated CONTRIBUTORS.md generation using COG ([891f728](https://github.com/smorinlabs/py-launch-blueprint/commit/891f7282b0bba91516830046e82655e80d68454b))
* add bandit + trufflehog ci workflows (itm-027 + itm-031) ([77cffa8](https://github.com/smorinlabs/py-launch-blueprint/commit/77cffa8840066616ec0dda2a637d16f7596eaa11))
* add commitlint.config.mjs (ITM-039) ([323f851](https://github.com/smorinlabs/py-launch-blueprint/commit/323f8510270159ba0463f2e4ef7fc0c990ceef31))
* add editorconfig-checker + yamllint + codespell ci jobs ([88ba93f](https://github.com/smorinlabs/py-launch-blueprint/commit/88ba93fdf12f62f833cea404206b64fdfe234ffa))
* Add force install targets to Makefile and refine setup guide & fix pre-commit fail on _version.py which is autogenerated  ([#256](https://github.com/smorinlabs/py-launch-blueprint/issues/256)) ([b1f4c51](https://github.com/smorinlabs/py-launch-blueprint/commit/b1f4c51d138c768d5594090f4c45d5c5df07a1b0))
* add helper to print PyPI/TestPyPI trusted-publisher form values ([450e261](https://github.com/smorinlabs/py-launch-blueprint/commit/450e261b43582e2328175c64a80d70a15c1575b1))
* add large-file ci guard (itm-028) ([7ac7716](https://github.com/smorinlabs/py-launch-blueprint/commit/7ac7716ef69d6f7f1a048642b1232a84201f045b))
* add lefthook.yml scaffolding (ITM-003) ([a1ff7d1](https://github.com/smorinlabs/py-launch-blueprint/commit/a1ff7d1a5fa3f6c060596bf5595a691ceb89dcf8))
* add LICENSE file (MIT, Steve Morin 2026) (ITM-078) ([6ddcf12](https://github.com/smorinlabs/py-launch-blueprint/commit/6ddcf12e43700407ea3429d723cb2a2aefbc709e))
* add make hook-check (itm-022) ([6ecf9a6](https://github.com/smorinlabs/py-launch-blueprint/commit/6ecf9a686852254f7155462450afbfd7937a4e76))
* add package.json + bun.lock (commitlint deps) (ITM-041) ([5643c9e](https://github.com/smorinlabs/py-launch-blueprint/commit/5643c9ed46f1d8dfef441e463bc21780569d27ae))
* add pre-filing verification to bug-report (itm-075) ([eabbc37](https://github.com/smorinlabs/py-launch-blueprint/commit/eabbc3792c4f48b2f064d49bf4a29122804ca544))
* add pytest marker taxonomy + default exclusion (ITM-046) ([b16ae40](https://github.com/smorinlabs/py-launch-blueprint/commit/b16ae40e900b9a305e33c0f418a5f2400260e04b))
* add script to bootstrap GitHub release environments ([00a0021](https://github.com/smorinlabs/py-launch-blueprint/commit/00a00218f30b1e7ffb3f443d392ed24d61cfca85))
* add scripts/check-gitleaks.sh wrapper (ITM-006) ([f225621](https://github.com/smorinlabs/py-launch-blueprint/commit/f2256217063cbad329d8f8a0cf9634c531f8d6af))
* add scripts/install-bun.sh installer (ITM-042) ([f270169](https://github.com/smorinlabs/py-launch-blueprint/commit/f270169cf66e864aacfdfb5db5f45329933e4d27))
* add scripts/install-gitleaks.sh installer (ITM-007) ([3e841ed](https://github.com/smorinlabs/py-launch-blueprint/commit/3e841ed270f2b21171748685e3fd878c4d50c260))
* add scripts/install-lefthook.sh installer (ITM-021) ([0bad271](https://github.com/smorinlabs/py-launch-blueprint/commit/0bad271d1ffa5768c7689d265193d0831d4d0778))
* bandit pre-push + codeql trio (itm-032 + itm-034/035/036) ([2bad8ed](https://github.com/smorinlabs/py-launch-blueprint/commit/2bad8ed3eacb684cbb668dcdafe510cbcd3e6b42))
* bump Python floor 3.10 -&gt; 3.12 (ITM-033 core) ([7076a55](https://github.com/smorinlabs/py-launch-blueprint/commit/7076a55200d030c9a81fb5abedc4bf3fcbe2af11))
* commitlint ci workflow (itm-037 + itm-038) ([b8f981f](https://github.com/smorinlabs/py-launch-blueprint/commit/b8f981f9822e1ec864eb9f313d21b1ba92b9c1bb))
* dependabot trio + retire cog/gitlint + changelog.yml workflow ([557a615](https://github.com/smorinlabs/py-launch-blueprint/commit/557a6152f80fd476f2081222f46722dc60cf4ae1))
* harden ci workflow (itm-024) ([7eed040](https://github.com/smorinlabs/py-launch-blueprint/commit/7eed040731deb807956e420095e20cb8f875332b))
* implement must-do project infrastructure ([15eef99](https://github.com/smorinlabs/py-launch-blueprint/commit/15eef99df5ea8eae07eac5e5c8ac505b5d72e7a3))
* **init:** add blueprint self-setup system (Phases 0-5) ([344e8eb](https://github.com/smorinlabs/py-launch-blueprint/commit/344e8ebb033435a7aa230e63f4d8636829d9fe76))
* **init:** add new-python-project skill — agent-guided bootstrap runbook ([71f11e2](https://github.com/smorinlabs/py-launch-blueprint/commit/71f11e26f21b06b42332af83b569e1c19d76ff25))
* **init:** add post_init.py — publishing/Codecov/RTD walkthrough ([5f5396e](https://github.com/smorinlabs/py-launch-blueprint/commit/5f5396e8f7c2b337b69cfcb5daa3654794b56d3d))
* integrate codecov for coverage reporting ([b95227f](https://github.com/smorinlabs/py-launch-blueprint/commit/b95227f15fa98d1a65c532b0864f64749b8b9fd2))
* justfile typecheck-&gt;ty + retire cog recipes + delete stale _version.py ([896375d](https://github.com/smorinlabs/py-launch-blueprint/commit/896375d8c1850b8668da3902e711ae14e0d84da2))
* justfile typecheck-&gt;ty + retire cog verify/bump/commit recipes ([ab4a9ed](https://github.com/smorinlabs/py-launch-blueprint/commit/ab4a9edfc9af6f3a84a318fce42f2fa0d5b72995))
* pep 639 license expression + py3.12/3.13 classifiers (ITM-070 partial) ([3d95bc8](https://github.com/smorinlabs/py-launch-blueprint/commit/3d95bc8ad3224b619c6afe9b9a4575ababa003d1))
* portable devcontainer (itm-067) ([bd3057d](https://github.com/smorinlabs/py-launch-blueprint/commit/bd3057dcd6b402a85cf5e0bf5f3b0e06cab9545e))
* pr template + release cutover doc (itm-077 + itm-060) ([9c54ecf](https://github.com/smorinlabs/py-launch-blueprint/commit/9c54ecfd4c34476e5c7eec6ee2239c79f8142e36))
* publish workflow + pypirc template (itm-048/049/050/051 + 059) ([1ec390c](https://github.com/smorinlabs/py-launch-blueprint/commit/1ec390cd8c4162de0f54b3ad1f06fd97c780c27f))
* readme badges + install/dev metadata (itm-081 + itm-082) ([7ccdb8e](https://github.com/smorinlabs/py-launch-blueprint/commit/7ccdb8e2d7df5afde4a78e0d465ff3305da01812))
* reconcile .gitignore (ITM-080 + ITM-064 cascade) ([d1e2156](https://github.com/smorinlabs/py-launch-blueprint/commit/d1e2156070ce0b36641a67a7b928564ad5dbb5e1))
* reconcile ruff config (ITM-018) ([48e3c08](https://github.com/smorinlabs/py-launch-blueprint/commit/48e3c081aa77e7164d789fe97b61156fc442e24c))
* release-please cluster (itm-052 + 053 + 054 + 055 + 056 + 057) ([1bd0344](https://github.com/smorinlabs/py-launch-blueprint/commit/1bd03440ff956cf073c9a0db59bd6f82cfdc1d44))
* retire pre-commit framework (itm-020 partial) ([fe96899](https://github.com/smorinlabs/py-launch-blueprint/commit/fe96899774e90bf4a5d0fc922856ccf7dab6f809))
* seed CHANGELOG.md for release-please (ITM-058) ([976dce8](https://github.com/smorinlabs/py-launch-blueprint/commit/976dce820351412642947dca68319ec2aa85a2bc))
* **skill:** adopt filter-after-trigger pattern — broad Python intent + Step 0 confirmation ([9fcb117](https://github.com/smorinlabs/py-launch-blueprint/commit/9fcb1173768ad8482e0d868cc63b3d99c6124433))
* split ci.yml into per-job structure (itm-025 + itm-026 + itm-030) ([8c98c2a](https://github.com/smorinlabs/py-launch-blueprint/commit/8c98c2ae42457891f1da14ccfd269a24594de4be))
* switch to pep 735 [dependency-groups] (itm-063) ([faba264](https://github.com/smorinlabs/py-launch-blueprint/commit/faba264e7a99c2c75413820bd2718d001a9def42))
* switch to uv_build + static version (adr-06 cutover; itm-073/074/070) ([5456b57](https://github.com/smorinlabs/py-launch-blueprint/commit/5456b57fa63cb0e294545886882c5a20d4ba29bf))
* track uv.lock (ITM-064) ([358a023](https://github.com/smorinlabs/py-launch-blueprint/commit/358a023d59177c4a6f6e589d846c6c2059305338))
* update contributors list and fix script paths ([208bd34](https://github.com/smorinlabs/py-launch-blueprint/commit/208bd346ec986b0e2b57ca742721215f2c42a4b0))
* update documentation to include Justfiles and versioning details ([adb937e](https://github.com/smorinlabs/py-launch-blueprint/commit/adb937e473614d052961312df8b850c3c81075a0))
* update documentation to include Justfiles and versioning details ([de5ac63](https://github.com/smorinlabs/py-launch-blueprint/commit/de5ac63f4ab2bcaa77e81056ad9fea38d304d4e6))
* wire bandit into lefthook pre-push (itm-032) ([a59668b](https://github.com/smorinlabs/py-launch-blueprint/commit/a59668b2d512ff153398fc75296ea3e84933099f))
* wire commitlint into lefthook commit-msg (ITM-040) ([8ef98e2](https://github.com/smorinlabs/py-launch-blueprint/commit/8ef98e2da2c523ad9215c80b75dd38bd75963535))
* wire editorconfig-checker + yamllint + codespell into lefthook pre-commit ([0de9787](https://github.com/smorinlabs/py-launch-blueprint/commit/0de9787ae73ae8960fc5220ca0e9b08c1da57e58))
* wire gitleaks into lefthook pre-commit (ITM-001) ([13672fa](https://github.com/smorinlabs/py-launch-blueprint/commit/13672fa312883efcddd2426f44c20af551987d37))
* wire gitleaks pre-push range scan (ITM-002) ([c89b1ed](https://github.com/smorinlabs/py-launch-blueprint/commit/c89b1ed956adba5705a0d08e4611a64898fedaf6))


### Bug Fixes

* add required permissions for GitHub Action ([af875bd](https://github.com/smorinlabs/py-launch-blueprint/commit/af875bddf4bdaef1e2be500a95c5c57dc704a53c))
* add ty to [dependency-groups].dev so 'uv run ty' works in ci ([d10a537](https://github.com/smorinlabs/py-launch-blueprint/commit/d10a5373d343f134d1407f35aca92adba0ac55d8))
* address all 9 copilot pr-review comments ([a5b8a65](https://github.com/smorinlabs/py-launch-blueprint/commit/a5b8a658fddcf3f514f6133ac02daa8a1bb0b19b))
* bump .windsurfrules + remaining doc reference to python 3.12+ ([8d83499](https://github.com/smorinlabs/py-launch-blueprint/commit/8d8349907f9fdf681b622bc47d4c2fab5242454e))
* bump readthedocs + docs/source python refs to 3.12+ (consistency) ([b07ed28](https://github.com/smorinlabs/py-launch-blueprint/commit/b07ed2836fd5e944d3ca4523845bc5814f8918c6))
* ci typecheck + projects.py _version import after adr-06 cutover ([115e65c](https://github.com/smorinlabs/py-launch-blueprint/commit/115e65cf0837d3091e66e18bca7b25ecd34fbff9))
* **ci:** apply ruff format + fix self-referencing codespell comment ([911dcab](https://github.com/smorinlabs/py-launch-blueprint/commit/911dcabfcc5d7ff22e4e9f96ad91c71d840ec1a3))
* ensure update-contributors branch exists before syncing ([#278](https://github.com/smorinlabs/py-launch-blueprint/issues/278)) ([268d80b](https://github.com/smorinlabs/py-launch-blueprint/commit/268d80bd14c8758d70afbed0fcabbfc9875c879c))
* improve GitHub Action configuration and add debugging ([347fd5f](https://github.com/smorinlabs/py-launch-blueprint/commit/347fd5f77266b7a626be6cdab73530d02267c1e5))
* indent issue-template contact_links list (itm-014 follow-up) ([e4619c6](https://github.com/smorinlabs/py-launch-blueprint/commit/e4619c612517d88f2f5d9866079254b9b73a734b))
* **init:** address CI failures — skill/ exclusion, lint config, codespell, manifest ([dea9b3d](https://github.com/smorinlabs/py-launch-blueprint/commit/dea9b3da476e05fb5f0e4df66405f1f8a0755606))
* **init:** address valid Copilot PR review comments ([2f74de7](https://github.com/smorinlabs/py-launch-blueprint/commit/2f74de7fe0ae7120164ebbd077cb7813d02882e0))
* install lefthook via Bun (ITM-021) ([2a33ec3](https://github.com/smorinlabs/py-launch-blueprint/commit/2a33ec35a861289dee7fde6ba2f21e7399ba4673))
* lefthook.yml — strip skip_output (v2 schema rejected both forms) ([dab7449](https://github.com/smorinlabs/py-launch-blueprint/commit/dab7449cf442a3e60f8d96eefb99e7991c5e9919))
* Refactor lint configuration and re-export main function ([7e78f3e](https://github.com/smorinlabs/py-launch-blueprint/commit/7e78f3e70a05207a0d0f932eb02d80dd7272b6da))
* repair changelog workflow cog config ([4ac53f2](https://github.com/smorinlabs/py-launch-blueprint/commit/4ac53f27edc2c8ee7a492d2bcec04fe97bd5be28))
* restore update-contributors.yml after broken reindent (cleanup) ([60b3933](https://github.com/smorinlabs/py-launch-blueprint/commit/60b3933d1a3131ffd62dee6b88701fc2f2812e23))
* switch to repo-sync/pull-request action ([f4050a6](https://github.com/smorinlabs/py-launch-blueprint/commit/f4050a604c64bb754d2757dd8c2d916434f92a2d))
* tests/test_cli.py _version import after adr-06 cutover ([3767972](https://github.com/smorinlabs/py-launch-blueprint/commit/376797219ea1a1eb37889babf908d06e920bf00d))
* tighten pypirc gitleaks allowlist ([270b47b](https://github.com/smorinlabs/py-launch-blueprint/commit/270b47b0c72eae884c7c8e93ace1a8db9436b8bd))
* update GitHub Action workflow for better compatibility ([5dd2e5d](https://github.com/smorinlabs/py-launch-blueprint/commit/5dd2e5d3e2120b80ad2122b3a2c4bb524db148f7))
* update setup-pypi-publishing.sh to reference publish.yml ([a54e901](https://github.com/smorinlabs/py-launch-blueprint/commit/a54e9012851ebf45d2756b5dd7e56faa2e233e6a))
* update workflow to use Python script instead of cog ([6379b4c](https://github.com/smorinlabs/py-launch-blueprint/commit/6379b4c91c4656ec05ee13940d6b489f4b602abd))
* use awk for more reliable text processing in GitHub Action ([13e73f7](https://github.com/smorinlabs/py-launch-blueprint/commit/13e73f7908f2010803b6c0c37caf569c3efc326a))
* use full ref path in git push command ([8f90a94](https://github.com/smorinlabs/py-launch-blueprint/commit/8f90a9462acfbfbf02bbf6482dd28415b611ef42))
* use PAT for GitHub Action authentication ([fa1e823](https://github.com/smorinlabs/py-launch-blueprint/commit/fa1e82321b0226a682a4e3e2d7a5fbc8a61abbca))
* uv_build module-root for flat layout (itm-074 follow-up) ([6accdce](https://github.com/smorinlabs/py-launch-blueprint/commit/6accdce85d98394dcbf469b82965c26f874f74f3))
* yamllint step-list indentation in must-do workflows ([25b571b](https://github.com/smorinlabs/py-launch-blueprint/commit/25b571b8b56cfed4c85bd79a1d4c07863bb548d5))


### Refactor

* simplify contributors update process ([9f6a6b4](https://github.com/smorinlabs/py-launch-blueprint/commit/9f6a6b4119e6e96f0a1bf5e65bfda602010627d2))
* **skill:** move skill from init/skill/ → skill/ ([48205ed](https://github.com/smorinlabs/py-launch-blueprint/commit/48205edecfd6ec16920776a00362c4d44bb64e38))

## Changelog

Entries below this line are generated by [release-please](https://github.com/googleapis/release-please)
from [Conventional Commits](https://www.conventionalcommits.org/) messages.
Do not edit by hand — the next release PR will overwrite manual changes.
