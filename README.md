# Infinity X Web Installer

A web installer for flashing the custom ROM "Project Infinity X" to an Android device using only a PC and Android browser. No need to install `platform-tools` (adb / fastboot commands) — everything is done over WebUSB in the browser.

- Live page: https://kotam6433-tech.github.io/infinityX-web-installer/
- Supported devices and downloads: [Project Infinity X official site](https://projectinfinity-x.com/downloads)

> ⚠️ **Please read this first**
> - Unlocking the bootloader will **erase all data** on the device. Back up your data beforehand.
> - A mistake during the process may leave your device unable to boot (so-called "bricking"). You proceed **at your own risk** (see the disclaimer below).
> - **Do not re-lock the bootloader** after flashing is complete. The device may become unable to boot.

## Features

- **Everything in the browser**: An 8-step wizard guides you through flashing images via WebUSB fastboot and installing the ROM itself via a custom-built WebUSB ADB sideload implementation.
- **Built-in supported-device database (103 devices)**: Enter your device's codename to instantly check whether it is officially supported, along with its model name, maintainer, and supported Android versions. You can also pick your device from a list. The data is automatically refreshed from the official repository once a week.
- **Direct download links**: Download links for ROMs and images use a direct-download format that skips interstitial waiting pages. There is no mirror selection. In our own testing, even via the fastest official mirror, downloading a ROM took about an hour. Depending on your connection and the time of day, it may take longer.
- **Google USB driver guide**: If your device is not recognized on Windows, the page includes where to get the official driver (URL) and how to install it via Device Manager.
- **Automatic check of the connected device**: The installer verifies that the connected device's product codename matches what you entered, and warns you if it is not a supported device (this does not block the process).

## Requirements

- A **Chromium-based browser** (Google Chrome, Microsoft Edge, etc.) is required. WebUSB is essential, so Firefox / Safari / iOS are not supported.
- Target device: a device officially supported by Project Infinity X (check the database built into the page).
- In addition to the device being flashed, you need a PC to operate from (or an Android device acting as the host).

## How to use

1. Open the live page ( https://kotam6433-tech.github.io/infinityX-web-installer/ ) directly in Chrome / Edge on your PC.
2. Follow the on-screen steps in order: pre-flight checks → prepare files → connect the device → unlock → flash images → format data → sideload the ROM.
3. Download links for the ROM and images are provided in the page (they link to the official distribution on SourceForge).

## Data sources

The supported-device database is based on data from the official Project Infinity X device information repository, [ProjectInfinity-X/official_devices](https://github.com/ProjectInfinity-X/official_devices). GitHub Actions (`.github/workflows/update-devices.yml`) runs `tools/update_db.py` once a week to automatically reflect changes from the official repository in the page's built-in data.

## Disclaimer

- This tool is an unofficial, personal project and is **not affiliated with Project Infinity X** in any way.
- The author takes no responsibility for any damage, including device failure or data loss, resulting from the use of this tool. It is provided **as-is**, without warranty of any kind.
- Unlocking the bootloader may void your device's warranty. Check the terms of your manufacturer / carrier.
- Re-locking the bootloader after flashing may render the device unable to boot. **Do not re-lock it.**

## Bug reports / contact

- X (formerly Twitter): [@heart_x_x__](https://x.com/heart_x_x__)

## License

MIT License (see [LICENSE](LICENSE)).

The original data of the supported-device database belongs to the official Project Infinity X repository (see "Data sources" above).

---

# Infinity X Web Installer（日本語）

カスタムROM「Project Infinity X」を、PCやandroidのブラウザだけで Android 端末に書き込むための Web インストーラです。`platform-tools`（adb / fastboot コマンド）のインストールは不要で、書き込みはすべてブラウザの WebUSB 経由で行います。

- 公開ページ: https://kotam6433-tech.github.io/infinityX-web-installer/
- 対応機種・配布ファイルの配布元: [Project Infinity X 公式サイト](https://projectinfinity-x.com/downloads)

> ⚠️ **必ずお読みください**
> - ブートローダーのアンロックを行うと、端末内のデータは**すべて消去**されます。事前にバックアップを取ってください。
> - 手順を誤ると端末が起動しなくなる（いわゆる「文鎮化」）可能性があります。実施は**自己責任**です（下記の免責事項も参照）。
> - 書き込み完了後に**ブートローダーを再ロックしないでください**。起動不能になるおそれがあります。

## 特徴

- **ブラウザだけで完結**: WebUSB fastboot によるイメージ書き込みと、独自実装の WebUSB ADB サイドロードによる ROM 本体のインストールまでを、8ステップのウィザード形式で案内します。
- **対応機種データベース内蔵（103機種）**: 端末のコードネームを入力すると、公式対応機種かどうか・機種名・メンテナー・対応 Android バージョンをその場で照合できます。一覧から機種を選ぶこともできます。データは週1回、公式リポジトリから自動で取り込まれます。
- **ダウンロードリンクは直リンク**: ROM本体やイメージのダウンロードリンクは、待機ページを経由しない直接ダウンロード形式です。ミラーの選択はありません。実際に試したところ、最も速い公式ミラー経由でもROMのダウンロードに約1時間かかりました。回線や時間帯によっては、さらに時間がかかることがあります。
- **Google USB ドライバの導入ガイド**: Windows で端末が認識されない場合のために、公式ドライバの入手先（URL）とデバイスマネージャーでの導入手順をページ内に掲載しています。
- **接続端末の自動チェック**: 接続した端末の製品コードネームと入力内容が一致するかを確認し、対応外の場合は警告を表示します（処理自体はブロックしません）。

## 動作環境

- **Chromium 系ブラウザ**（Google Chrome / Microsoft Edge など）が必要です。WebUSB が必須のため、Firefox / Safari / iOS では動作しません。
- 対応端末: Project Infinity X が公式に対応している機種（ページ内のデータベースで確認できます）。
- 書き込み先の端末とは別に、操作用の PC（またはホスト役の Android 端末）が必要です。

## 使い方

1. 公開ページ（ https://kotam6433-tech.github.io/infinityX-web-installer/ ）を PC の Chrome / Edge で直接開きます。
2. 画面の案内に従って、事前チェック → ファイルの準備 → 端末の接続 → アンロック → イメージ書き込み → 初期化（Format data）→ ROM のサイドロード、の順に進めます。
3. ROM 本体やイメージのダウンロードリンクはページ内に用意されています（SourceForge の公式配布へリンクしています）。

## データの出典

対応機種データベースは、Project Infinity X 公式のデバイス情報リポジトリ [ProjectInfinity-X/official_devices](https://github.com/ProjectInfinity-X/official_devices) のデータを基にしています。GitHub Actions（`.github/workflows/update-devices.yml`）が週1回 `tools/update_db.py` を実行し、公式リポジトリの変更をページ内蔵データへ自動反映します。

## 免責事項

- 本ツールは **Project Infinity X 公式とは無関係**の、個人による非公式ツールです。
- 本ツールの使用によって生じた端末の故障・データの消失・その他のいかなる損害についても、作者は責任を負いません。**無保証（as-is）**で提供されます。
- ブートローダーのアンロックにより、端末の保証が失効する場合があります。各メーカー・キャリアの条件を確認してください。
- 書き込み完了後にブートローダーを再ロックすると端末が起動しなくなる可能性があります。**再ロックは行わないでください。**

## 不具合報告・お問い合わせ

- X（旧 Twitter）: [@heart_x_x__](https://x.com/heart_x_x__)

## ライセンス

MIT License（[LICENSE](LICENSE) を参照）。

対応機種データベースの原データは Project Infinity X 公式リポジトリ（上記「データの出典」）に帰属します。
