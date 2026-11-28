# Infinity X Web Installer

カスタムROM「Project Infinity X」を、PCのブラウザだけで Android 端末に書き込むための Web インストーラです。`platform-tools`（adb / fastboot コマンド）のインストールは不要で、書き込みはすべてブラウザの WebUSB 経由で行います。

- 公開ページ: https://kotam6433-tech.github.io/infinityX-web-installer/
- 対応機種・配布ファイルの配布元: [Project Infinity X 公式サイト](https://projectinfinity-x.com/downloads)

> ⚠️ **必ずお読みください**
> - ブートローダーのアンロックを行うと、端末内のデータは**すべて消去**されます。事前にバックアップを取ってください。
> - 手順を誤ると端末が起動しなくなる（いわゆる「文鎮化」）可能性があります。実施は**自己責任**です（下記の免責事項も参照）。
> - 書き込み完了後に**ブートローダーを再ロックしないでください**。起動不能になるおそれがあります。

## 特徴

- **ブラウザだけで完結**: WebUSB fastboot によるイメージ書き込みと、独自実装の WebUSB ADB サイドロードによる ROM 本体のインストールまでを、8ステップのウィザード形式で案内します。
- **対応機種データベース内蔵（103機種）**: 端末のコードネームを入力すると、公式対応機種かどうか・機種名・メンテナー・対応 Android バージョンをその場で照合できます。一覧から機種を選ぶこともできます。データは週1回、公式リポジトリから自動で取り込まれます。
- **地域に合わせたダウンロード最適化**: SourceForge のダウンロードリンクは、お使いの地域（タイムゾーン）から推定した近いミラーに自動で切り替わります。手動での切り替えも可能です。
- **Google USB ドライバの導入ガイド**: Windows で端末が認識されない場合のために、公式ドライバの入手先（URL）とデバイスマネージャーでの導入手順をページ内に掲載しています。
- **接続端末の自動チェック**: 接続した端末の製品コードネームと入力内容が一致するかを確認し、対応外の場合は警告を表示します（処理自体はブロックしません）。

## 動作環境

- **Chromium 系ブラウザ**（Google Chrome / Microsoft Edge など）が必要です。WebUSB が必須のため、Firefox / Safari / iOS では動作しません。
- 対応端末: Project Infinity X が公式に対応している機種（ページ内のデータベースで確認できます）。
- 書き込み先の端末とは別に、操作用の PC（またはホスト役の Android 端末）が必要です。

## 使い方

1. 公開ページ（ https://USERNAME.github.io/infinity-x-web-installer/ ）を PC の Chrome / Edge で直接開きます。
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
