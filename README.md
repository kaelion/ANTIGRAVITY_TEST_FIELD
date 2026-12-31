# 《方寸之間 自有光明》— AI 手繪水彩繪本風 1080p 動態歌詞 MV

![方寸之間 自有光明 片頭畫面](mv_assets/previews/preview_01_opening.jpg)

> **「知止而後有定，定而後能靜；心塵落盡，方見本明。」**
>
> 一首以《大學》哲思為靈感的台語抒情民謠（68 BPM，原曲 04:52，含 2027 新年煙火祝福壓軸全長 **05:02**），由溫潤毛氈鋼琴、大提琴獨奏、室內弦樂與男女聲對唱交織而成。本專案從音訊能量對拍分析、11 幕風格統一手繪水彩繪本分鏡生成，到次像素平滑運鏡、柔光微塵粒子、思源宋體動態歌詞，以及壓軸**「2027 新年新氣象・祝各位前賢 聖凡如意」**光暈流線煙火綻放，完整收錄所有素材與可重現程式碼。

---

## 成品影片與下載

| 版本 | 規格 | 位置 |
| :--- | :--- | :--- |
| **1080p 完整動態歌詞 MV（含 2027 新年煙火壓軸）** | 1920×1080 @ 24fps、05:02、H.264（83.4 MB）、[YouTube 今晚 11:30 首播](https://youtu.be/DwzkCDapizA) | [`方寸之間自有光明_MV_1080p.mp4`](./方寸之間自有光明_MV_1080p.mp4) |
| **2027 新年祝賀直式 Shorts（含 11:30 首播預告）** | 1080×1920 @ 24fps、00:46.5、H.264（33.4 MB，天合/天儀 大事紀 謹賀） | [`方寸之間自有光明_2027新年祝賀_Shorts.mp4`](./方寸之間自有光明_2027新年祝賀_Shorts.mp4) |
| **YouTube 專屬封面縮圖（2027 煙火版）** | 1920×1080 JPEG（607 KB，符合 YouTube 2 MB 縮圖上限） | [`mv_assets/youtube_thumbnail_2027.jpg`](mv_assets/youtube_thumbnail_2027.jpg) |
| **同步字幕檔（SRT）** | UTF-8 繁體中文／台語典雅用字，共 33 句對拍時間軸（可直接上傳 YouTube CC） | [`方寸之間自有光明.srt`](./方寸之間自有光明.srt) |
| **原始音檔** | 立體聲 48 kHz MP3（04:52.39） | [`方寸之間自有光明(2).mp3`](./方寸之間自有光明(2).mp3) |
| **合成腳本與分鏡設定** | 橫式 [`render_mv.py`](./render_mv.py) / 直式 [`render_shorts.py`](./render_shorts.py) / [`storyboard.json`](mv_assets/storyboard.json) | 皆支援一鍵重現渲染 |

---

## 實際渲染畫面預覽

| 片頭歌名卡（00:08） | 主歌一・窗邊提心茶（00:32） |
| :---: | :---: |
| ![片頭歌名卡](mv_assets/previews/preview_01_opening.jpg) | ![主歌一](mv_assets/previews/preview_02_verse1.jpg) |

| 副歌一・方寸庭園蓮池（01:43） | 副歌二・雲散月明星潭（03:08） |
| :---: | :---: |
| ![副歌一](mv_assets/previews/preview_03_chorus1.jpg) | ![副歌二](mv_assets/previews/preview_04_moonlake.jpg) |

| 終章高潮・千帆過盡日出（04:09） | 片尾落款・回歸晨光木窗（04:43） |
| :---: | :---: |
| ![終章高潮](mv_assets/previews/preview_05_climax.jpg) | ![片尾落款](mv_assets/previews/preview_06_ending.jpg) |

| 2027 新年祝福・煙火升空綻放（04:54） | 2027 新年祝福・流線花火壓軸（04:55） |
| :---: | :---: |
| ![2027 新年煙火壓軸 1](mv_assets/previews/preview_07_newyear_fireworks.jpg) | ![2027 新年煙火壓軸 2](mv_assets/previews/preview_08_newyear_peak.jpg) |

---

## 11 幕水彩繪本分鏡表（Storyboard）

所有分鏡圖均以相同「溫潤手繪水彩 × 宣紙質感 × 細膩棕褐墨線」視覺基準生成，並透過 2.2 秒緩動交叉淡入淡出與次像素 Ken Burns 運鏡銜接：

| 幕次 | 時間區段 | 段落 | 分鏡原畫 | 畫面意象與運鏡設計 |
| :---: | :--- | :--- | :--- | :--- |
| **01** | `00:00 – 00:28` | Intro | [`01_dawn_window.jpg`](mv_assets/scenes/01_dawn_window.jpg) | 晨曦微亮的木造茶室格窗與遠山薄霧；緩慢推進並浮現片頭歌名 |
| **02** | `00:28 – 00:56` | Verse 1（男） | [`02_morning_tea.jpg`](mv_assets/scenes/02_morning_tea.jpg) | 窗邊尚有餘溫的手作陶杯熱茶與嫋嫋茶煙、遠方山徑微霧；微幅推鏡 |
| **03** | `00:56 – 01:25` | Verse 1（女） | [`03_dusty_mirror.jpg`](mv_assets/scenes/03_dusty_mirror.jpg) | 蒙著薄塵的木框圓鏡映照清朗晨空與綠葉；緩慢拉遠橫移 |
| **04** | `01:25 – 01:39` | Pre-Chorus 1 | [`04_falling_leaves.jpg`](mv_assets/scenes/04_falling_leaves.jpg) | 山坡古樟樹在晨風中飄落金黃秋葉歸根；順著落葉斜向輕移 |
| **05** | `01:39 – 02:21` | Chorus 1 + 間奏 | [`05_courtyard_light.jpg`](mv_assets/scenes/05_courtyard_light.jpg) | 靜謐傳統木造庭院與方寸蓮池映照暖金晨光；緩慢聚焦池心微光 |
| **06** | `02:21 – 02:51` | Verse 2 | [`06_open_book_rain.jpg`](mv_assets/scenes/06_open_book_rain.jpg) | 暖光油燈與掀開的古老線裝書頁，窗外斜落平和山雨；由左向右平移 |
| **07** | `02:51 – 03:34` | Pre-Chorus 2 + Chorus 2 | [`07_moon_starlight_lake.jpg`](mv_assets/scenes/07_moon_starlight_lake.jpg) | 雲開見明月、如鏡湖面與木棧道倒映滿天星辰；柔光粒子轉為銀金星塵 |
| **08** | `03:34 – 03:51` | Bridge | [`08_golden_clouds_ridge.jpg`](mv_assets/scenes/08_golden_clouds_ridge.jpg) | 登高遠眺雲海下漸隱的萬家燈火，上方層雲綻放金橘曙光；由下往上仰升 |
| **09** | `03:51 – 04:20` | Final Chorus | [`09_thousand_sails_sunrise.jpg`](mv_assets/scenes/09_thousand_sails_sunrise.jpg) | 千帆過盡的壯闊金色海灣與破雲朝霞光束；宏大推進呼應管弦高潮 |
| **10** | `04:20 – 04:47` | Outro | [`10_luminous_return.jpg`](mv_assets/scenes/10_luminous_return.jpg) | 首尾呼應回到澄澈明亮的木窗與靜止茶杯；浮現歌曲片尾落款 |
| **11** | `04:47 – 05:02` | 2027 新年祝福彩蛋 | [`11_new_year_sky.jpg`](mv_assets/scenes/11_new_year_sky.jpg) | 台灣暮色山海星空與漁港燈火；13 波光暈流線煙火升空綻放並映照海面，伴隨「**2027 新年新氣象・祝各位前賢 聖凡如意**」祝福字卡與立體聲柔和遠景煙火尾聲 |

---

## 專案目錄結構

```text
ANTIGRAVITY_TEST_FIELD/
├── README.md                          # 本專案完整說明文件
├── 方寸之間自有光明(2).mp3              # 原始歌曲音檔（48 kHz 立體聲）
├── 方寸之間自有光明_MV_1080p.mp4        # 完整 1080p 動態歌詞 MV（含 2027 新年煙火壓軸）
├── 方寸之間自有光明.srt                 # 完整對拍 SRT 字幕檔（可上傳 YouTube CC）
├── render_mv.py                       # 1080p 多核心平行合成腳本（含煙火物理與尾聲混音）
└── mv_assets/
    ├── storyboard.json                # 結構化 11 幕分鏡、運鏡、33 句歌詞與 13 波煙火設定
    ├── scenes/                        # 11 張手繪水彩分鏡原畫（01_dawn_window.jpg ~ 11_new_year_sky.jpg）
    └── previews/                      # 8 張 MV 實際渲染關鍵幀截圖（preview_01 ~ preview_08）
```

---

## 技術亮點與重現方式

### 視覺與合成設計
- **次像素平滑運鏡**：將 11 張分鏡原畫預先超採樣至 `2304×1296`，再以 `PIL.Image.Transform.AFFINE` 浮點座標計算每格裁切，徹底消除傳統整數裁切產生的微抖動。
- **音訊響度連動粒子**：解析原曲 16 kHz RMS 能量曲線，驅動 52 顆柔光微塵粒子隨鋼琴、大提琴與管弦高潮自然明暗呼吸，並在月湖與夜空段落自動過渡為銀金星塵色調。
- **物理流線花火與立體聲尾聲**：以空氣阻力與重力軌跡繪製 13 波雙環菊花／垂柳煙火，疊加高斯柔光泛白、雲層閃光、平靜海面倒影，並依煙火左右方位合成輕柔遠景煙火聲響與大調共鳴餘韻。
- **正體思源宋體排版**：精準指定 `NotoSerifCJK-Regular.ttc` / `NotoSerifCJK-Bold.ttc` 的 `index=3`（`Noto Serif CJK TC`），搭配零邊界徑向光暈與底部電影感微暗漸層，兼顧亮暗場景的清晰閱讀性。

### 本機重新渲染（含微調歌詞或時間軸）
1. 安裝環境依賴（Linux / macOS）：
   ```bash
   sudo apt-get install -y ffmpeg fonts-noto-cjk
   pip install pillow numpy
   ```
2. 若想修改任何一句歌詞、字幕時間點或運鏡幅度，直接編輯 [`render_mv.py`](./render_mv.py) 中的 `SCENES` 或 `LYRICS` 清單。
3. 執行 4 核心平行合成（同時重新輸出 `方寸之間自有光明.srt` 與 `方寸之間自有光明_MV_1080p.mp4`）：
   ```bash
   python3 render_mv.py
   ```

---

<details>
<summary><strong>展開檢視完整潤飾字幕歌詞（共 33 句）</strong></summary>

```text
[Verse 1 — Male]
窗仔邊的微光　照入猶未冷的提心茶
昨暝紛擾的聲響　猶原佇心頭輕輕搖
咱人總是一直追　追尋遠方的答案
煞毋識停落腳步　聽看覓靈魂聲音

[Verse 1 — Female & Soft Duet]
鏡面覆了一層灰　遮住原本的清澈
佇得失之間徘徊　心也綴咧起皺褶
無急欲辯解啥物　也免向誰來證明
干焦佇一喘一息之間　將喧嘩慢慢放輕

[Pre-Chorus 1]
風吹過樹尾　落葉歸根毋識驚惶
世間萬物　攏有家己的方向

[Chorus 1]
知止而後有定　定而後能靜
佇方寸之間　守住起初的清明
拭去昨暝的心塵　無染世事的喧騰
原來彼道光　一直攏佇心肝底深處等

[Verse 2]
桌頂掀開的書頁　寫著古老的箴言
格去多餘的執念　才看見真實的世界
代誌有終始的次序　心有安頓的疆界
當內在不再搖動　風雨也變做和諧

[Pre-Chorus 2]
雲散見月明　水靜才會當映照星辰
一步一念　攏是修行

[Chorus 2]
知止而後有定　定而後能靜
佇方寸之間　守住起初的清明
拭去昨暝的心塵　無染世事的喧騰
原來彼道光　一直攏佇心肝底深處等

[Bridge]
無為外物所役　無為浮名所困
將繁華還予世界　將寧靜留予家己
明德本自具足　何必向外苦苦追尋

[Final Chorus]
知止而後有定　定而後能靜
佇方寸之間　照見本自具足的明德
看盡千帆過盡　猶原保有赤子純真
這一份篤定　陪咱走過歲月每一程

[Outro]
心塵落盡　方見本明
方寸之間　自有光明
```

</details>
