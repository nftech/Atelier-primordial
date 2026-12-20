"""The interface in six languages, and the kit's settings (language, data folder).

t('English text') gives the text in the chosen language; English is the key and the fallback.
Only the interface is translated. Files, sheets and results stay as they are, so everyone can read each other's.
Since 1.26 the settings are a profile kept on this computer, outside the kit's folder, so that a new version starts
with them (language, nickname, data folder, the desk, the quests): profil.json in
  Windows   %APPDATA%\\Atelier primordial\\
  macOS     ~/Library/Application Support/Atelier primordial/
  Linux     ~/.config/atelier-primordial/  (or $XDG_CONFIG_HOME)
ATELIER_PROFIL=<folder> puts it elsewhere. A file named PORTABLE in the kit's folder keeps the settings in config.json
beside the kit, as before 1.26 (for a USB key). The first time, the profile is taken from the config.json of this kit
or of an earlier kit unpacked next to it (the newest), which is left as it is.
"""
import json
import os
import sys
from pathlib import Path

LANGUAGES = (('en', 'English'), ('fr', 'Français'), ('de', 'Deutsch'), ('es', 'Español'), ('ja', '日本語'), ('zh', '中文'))
KIT = Path(__file__).resolve().parent.parent
BESIDE = KIT / 'config.json'


def profile_home():
    """The folder of the kept profile (1.26)."""
    if os.environ.get('ATELIER_PROFIL'):
        return Path(os.environ['ATELIER_PROFIL'])
    if sys.platform.startswith('win'):
        return Path(os.environ.get('APPDATA') or Path.home() / 'AppData' / 'Roaming') / 'Atelier primordial'
    if sys.platform == 'darwin':
        return Path.home() / 'Library' / 'Application Support' / 'Atelier primordial'
    return Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'atelier-primordial'


def portable():
    return (KIT / 'PORTABLE').exists()


DEFAULT = BESIDE if portable() else profile_home() / 'profil.json'
CONFIG = DEFAULT
_LOOKED = []


def earlier_configs():
    """config.json of this kit and of earlier kits unpacked next to it (one or two folders up), newest first."""
    found = [BESIDE] if BESIDE.exists() else []
    for up, pattern in ((KIT.parent, '*/config.json'), (KIT.parent.parent, '*/*/config.json')):
        try:
            for f in sorted(up.glob(pattern))[:400]:
                if f.parent != KIT and (f.parent / 'primordial' / '__init__.py').exists() and f not in found:
                    found.append(f)
        except OSError:
            pass
    return sorted(found, key=lambda f: f.stat().st_mtime, reverse=True)


def take_earlier():
    """The first time, the profile is the settings of the newest earlier kit (copied, never moved). Returns its path."""
    if CONFIG != DEFAULT or CONFIG.exists() or _LOOKED:
        return None
    _LOOKED.append(1)
    for f in earlier_configs():
        try:
            s = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if isinstance(s, dict):
            s['repris_de'] = str(f)
            _write(s)
            return f
    return None


def _write(s):
    try:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG.with_name(CONFIG.name + '.tmp')
        tmp.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding='utf-8')
        tmp.replace(CONFIG)
    except OSError:
        pass

T = {
    # ---- window: look and play ----
    'Atelier primordial · look at the worlds': dict(
        fr='Atelier primordial · regarder les mondes', de='Atelier primordial · die Welten ansehen',
        es='Atelier primordial · mirar los mundos', ja='Atelier primordial · 世界を見る', zh='Atelier primordial · 观察世界'),
    'clicks': dict(fr='clics', de='Klicks', es='clics', ja='クリック', zh='次点击'),
    'Pause': dict(fr='Pause', de='Pause', es='Pausa', ja='一時停止', zh='暂停'),
    'Go on': dict(fr='Reprendre', de='Weiter', es='Seguir', ja='再開', zh='继续'),
    'Picture': dict(fr='Image', de='Bild', es='Imagen', ja='画像', zh='图像'),
    'Note': dict(fr='Note', de='Notiz', es='Nota', ja='メモ', zh='笔记'),
    'Keep creature': dict(fr='Garder la créature', de='Kreatur behalten', es='Guardar criatura', ja='生き物を保存', zh='保存生物'),
    'Open': dict(fr='Ouvrir', de='Öffnen', es='Abrir', ja='開く', zh='打开'),
    'Share': dict(fr='Partager', de='Teilen', es='Compartir', ja='共有', zh='分享'),
    'Colours': dict(fr='Couleurs', de='Farben', es='Colores', ja='色', zh='颜色'),
    'Play': dict(fr='Jouer', de='Spielen', es='Jugar', ja='プレイ', zh='开始游戏'),
    'Best scores': dict(fr='Meilleurs scores', de='Bestenliste', es='Mejores puntuaciones', ja='ハイスコア', zh='最高分'),
    'Drag: turn · wheel: cut · double click: pause · in a game, click: feed, right click: destroy, + and -: size': dict(
        fr='Glisser : tourner · molette : couper · double-clic : pause · en jeu, clic : nourrir, clic droit : détruire, + et − : taille',
        de='Ziehen: drehen · Mausrad: schneiden · Doppelklick: Pause · im Spiel: Klick füttert, Rechtsklick zerstört, + und −: Größe',
        es='Arrastrar: girar · rueda: cortar · doble clic: pausa · en el juego, clic: alimentar, clic derecho: destruir, + y −: tamaño',
        ja='ドラッグ：回転 · ホイール：断面 · ダブルクリック：一時停止 · ゲーム中、クリック：栄養を与える、右クリック：壊す、＋と−：大きさ',
        zh='拖动：旋转 · 滚轮：剖切 · 双击：暂停 · 游戏中，单击：喂养，右键：破坏，+ 和 −：大小'),
    'step {pas} · {regles} rules · effective number {d} · colours {c}': dict(
        fr='pas {pas} · {regles} règles · nombre effectif {d} · couleurs {c}',
        de='Schritt {pas} · {regles} Regeln · effektive Anzahl {d} · Farben {c}',
        es='paso {pas} · {regles} reglas · número efectivo {d} · colores {c}',
        ja='ステップ {pas} · ルール {regles} 個 · 有効数 {d} · 色：{c}',
        zh='第 {pas} 步 · {regles} 条规则 · 有效数 {d} · 颜色：{c}'),
    'by rule': dict(fr='par règle', de='nach Regel', es='por regla', ja='ルール別', zh='按规则'),
    'by kingdom': dict(fr='par règne', de='nach Reich', es='por reino', ja='界別', zh='按界'),
    'by CRISPR': dict(fr='par CRISPR', de='nach CRISPR', es='por CRISPR', ja='CRISPR別', zh='按 CRISPR'),
    'by matter': dict(fr='par matière', de='nach Materie', es='por materia', ja='物質別', zh='按物质'),
    'by rule (no CRISPR here)': dict(fr='par règle (pas de CRISPR ici)', de='nach Regel (hier kein CRISPR)',
                                     es='por regla (aquí no hay CRISPR)', ja='ルール別（ここにはCRISPRなし）', zh='按规则（此处无 CRISPR）'),
    'Picture kept in {p}': dict(fr='Image gardée dans {p}', de='Bild gespeichert in {p}', es='Imagen guardada en {p}',
                                ja='画像を保存しました：{p}', zh='图像已保存到 {p}'),
    'Note kept in {p}': dict(fr='Note gardée dans {p}', de='Notiz gespeichert in {p}', es='Nota guardada en {p}',
                             ja='メモを保存しました：{p}', zh='笔记已保存到 {p}'),
    'Creature kept in {p}': dict(fr='Créature gardée dans {p}', de='Kreatur gespeichert in {p}', es='Criatura guardada en {p}',
                                 ja='生き物を保存しました：{p}', zh='生物已保存到 {p}'),
    'Notebook ready to send: {p}': dict(fr='Carnet prêt à envoyer : {p}', de='Notizbuch bereit zum Senden: {p}',
                                        es='Cuaderno listo para enviar: {p}', ja='送信できるノート：{p}', zh='笔记本可以发送了：{p}'),
    'Replaying the shared creature to step {n}…': dict(
        fr='La créature partagée est rejouée jusqu\'au pas {n}…', de='Die geteilte Kreatur wird bis Schritt {n} nachgespielt…',
        es='Reproduciendo la criatura compartida hasta el paso {n}…', ja='共有された生き物をステップ {n} まで再生中…',
        zh='正在重放共享的生物，直到第 {n} 步…'),
    'Ball of radius {r}': dict(fr='Boule de rayon {r}', de='Kugel mit Radius {r}', es='Bola de radio {r}', ja='球の半径 {r}', zh='球的半径 {r}'),
    'Click on matter (not on air).': dict(fr='Cliquez sur de la matière (pas sur le vide).', de='Auf Materie klicken (nicht auf Luft).',
                                          es='Haga clic en la materia (no en el vacío).', ja='物質の上をクリックしてください（空気ではなく）。',
                                          zh='请点击物质（不是空处）。'),
    'Game · {n} steps, {k} clicks · click: feed, right click: destroy': dict(
        fr='Partie · {n} pas, {k} clics · clic : nourrir, clic droit : détruire',
        de='Spiel · {n} Schritte, {k} Klicks · Klick: füttern, Rechtsklick: zerstören',
        es='Partida · {n} pasos, {k} clics · clic: alimentar, clic derecho: destruir',
        ja='ゲーム · {n} ステップ、{k} クリック · クリック：栄養、右クリック：破壊',
        zh='游戏 · {n} 步，{k} 次点击 · 单击：喂养，右键：破坏'),
    'Game · step {pas} of {n} · clicks left {k} · ball {r} · score {s}': dict(
        fr='Partie · pas {pas} sur {n} · clics restants {k} · boule {r} · score {s}',
        de='Spiel · Schritt {pas} von {n} · Klicks übrig {k} · Kugel {r} · Punkte {s}',
        es='Partida · paso {pas} de {n} · clics restantes {k} · bola {r} · puntuación {s}',
        ja='ゲーム · ステップ {pas}/{n} · 残りクリック {k} · 球 {r} · スコア {s}',
        zh='游戏 · 第 {pas}/{n} 步 · 剩余点击 {k} · 球 {r} · 得分 {s}'),
    'Game over · score {s}': dict(fr='Partie finie · score {s}', de='Spiel vorbei · Punkte {s}', es='Fin de la partida · puntuación {s}',
                                  ja='ゲーム終了 · スコア {s}', zh='游戏结束 · 得分 {s}'),
    ' · rank {k} of your best scores': dict(fr=' · rang {k} de vos meilleurs scores', de=' · Platz {k} Ihrer Bestenliste',
                                            es=' · puesto {k} de sus mejores puntuaciones', ja=' · あなたのハイスコアで {k} 位',
                                            zh=' · 在你的最高分中排第 {k} 名'),
    'Game kept with its fingerprint {f}… in {p}': dict(
        fr='Partie gardée avec son empreinte {f}… dans {p}', de='Spiel mit seinem Fingerabdruck {f}… gespeichert in {p}',
        es='Partida guardada con su huella {f}… en {p}', ja='ゲームをフィンガープリント {f}… とともに保存：{p}',
        zh='游戏已连同指纹 {f}… 保存到 {p}'),
    'No game yet: press Play.': dict(fr='Pas encore de partie : appuyez sur Jouer.', de='Noch kein Spiel: auf Spielen drücken.',
                                     es='Todavía no hay partidas: pulse Jugar.', ja='まだゲームがありません。「プレイ」を押してください。',
                                     zh='还没有游戏：请按“开始游戏”。'),
    'Each score can be checked: python -m primordial verifier_partie partie_….json': dict(
        fr='Chaque score peut être vérifié : python -m primordial verifier_partie partie_….json',
        de='Jede Punktzahl lässt sich prüfen: python -m primordial verifier_partie partie_….json',
        es='Cada puntuación se puede comprobar: python -m primordial verifier_partie partie_….json',
        ja='どのスコアも検証できます：python -m primordial verifier_partie partie_….json',
        zh='每个得分都可以核验：python -m primordial verifier_partie partie_….json'),
    'A note about this world': dict(fr='Une note sur ce monde', de='Eine Notiz zu dieser Welt', es='Una nota sobre este mundo',
                                    ja='この世界についてのメモ', zh='关于这个世界的笔记'),
    'What you see, what you think it is, what would test it.': dict(
        fr='Ce que vous voyez, ce que vous pensez que c\'est, ce qui le testerait.',
        de='Was Sie sehen, was Sie dafür halten, was es prüfen würde.',
        es='Lo que ve, lo que cree que es, lo que lo pondría a prueba.',
        ja='見えるもの、それが何だと思うか、何で確かめられるか。', zh='你看到了什么，你认为它是什么，怎样能检验它。'),
    'Your name for the scores': dict(fr='Votre nom pour les scores', de='Ihr Name für die Bestenliste', es='Su nombre para las puntuaciones',
                                     ja='スコアに表示する名前', zh='用于得分榜的名字'),
    'A name or a nickname (optional):': dict(fr='Un nom ou un pseudonyme (facultatif) :', de='Ein Name oder Spitzname (freiwillig):',
                                             es='Un nombre o un apodo (opcional):', ja='名前またはニックネーム（任意）：', zh='名字或昵称（可选）：'),
    'Open a creature (creature.json)': dict(fr='Ouvrir une créature (creature.json)', de='Eine Kreatur öffnen (creature.json)',
                                            es='Abrir una criatura (creature.json)', ja='生き物を開く (creature.json)', zh='打开生物 (creature.json)'),
    'Kept physics: {name}': dict(fr='Physique gardée : {name}', de='Gespeicherte Physik: {name}', es='Física guardada: {name}',
                                 ja='保存された物理：{name}', zh='保留的物理：{name}'),
    'Capture run: simulated CRISPR at its default rates (Lagune)': dict(
        fr='Capture : CRISPR simulé à ses taux par défaut (Lagune)', de='Aufnahme: simuliertes CRISPR mit Standardraten (Lagune)',
        es='Captura: CRISPR simulado con sus tasas por defecto (Lagune)', ja='キャプチャ：既定の率のシミュレートCRISPR（Lagune）',
        zh='采集：默认速率的模拟 CRISPR（Lagune）'),
    'Capture run: plants and fungi under light': dict(fr='Capture : plantes et champignons sous la lumière',
                                                      de='Aufnahme: Pflanzen und Pilze im Licht', es='Captura: plantas y hongos bajo la luz',
                                                      ja='キャプチャ：光の下の植物と菌類', zh='采集：光照下的植物和真菌'),
    'Capture run: plants, fungi and eaters under light': dict(
        fr='Capture : plantes, champignons et mangeurs sous la lumière', de='Aufnahme: Pflanzen, Pilze und Fresser im Licht',
        es='Captura: plantas, hongos y comedores bajo la luz', ja='キャプチャ：光の下の植物、菌類、捕食者', zh='采集：光照下的植物、真菌和捕食者'),
    'Study 6, start {k}: {name}, seed {g}, {arm}': dict(
        fr='Étude 6, départ {k} : {name}, graine {g}, {arm}', de='Studie 6, Start {k}: {name}, Seed {g}, {arm}',
        es='Estudio 6, salida {k}: {name}, semilla {g}, {arm}', ja='研究6、開始 {k}：{name}、シード {g}、{arm}',
        zh='研究 6，起点 {k}：{name}，种子 {g}，{arm}'),
    'without CRISPR': dict(fr='sans CRISPR', de='ohne CRISPR', es='sin CRISPR', ja='CRISPRなし', zh='无 CRISPR'),
    'with CRISPR': dict(fr='avec CRISPR', de='mit CRISPR', es='con CRISPR', ja='CRISPRあり', zh='有 CRISPR'),
    'CRISPR without insertions': dict(fr='CRISPR sans insertions', de='CRISPR ohne Einfügungen', es='CRISPR sin inserciones',
                                      ja='挿入なしのCRISPR', zh='无插入的 CRISPR'),
    'Shared creature: {m}': dict(fr='Créature partagée : {m}', de='Geteilte Kreatur: {m}', es='Criatura compartida: {m}',
                                 ja='共有された生き物：{m}', zh='共享的生物：{m}'),
    # ---- launcher ----
    'Atelier primordial · open kit': dict(fr='Atelier primordial · kit ouvert', de='Atelier primordial · offenes Kit',
                                          es='Atelier primordial · kit abierto', ja='Atelier primordial · オープンキット', zh='Atelier primordial · 开放套件'),
    'A 3D artificial-life world in Python. Watch it, play with it, run its studies again. Nothing here is declared alive.': dict(
        fr='Un monde de vie artificielle en 3D, en Python. Regardez-le, jouez avec, refaites ses études. Rien ici n\'est déclaré vivant.',
        de='Eine 3D-Welt künstlichen Lebens in Python. Ansehen, damit spielen, ihre Studien wiederholen. Nichts hier wird für lebendig erklärt.',
        es='Un mundo de vida artificial en 3D, en Python. Mírelo, juegue con él, repita sus estudios. Nada aquí se declara vivo.',
        ja='Pythonで書かれた3Dの人工生命の世界。見る、遊ぶ、研究をやり直す。ここにあるものは生きているとは主張しません。',
        zh='用 Python 编写的三维人工生命世界。观察它、和它互动、重做它的研究。这里没有任何东西被宣称为活的。'),
    'File': dict(fr='Fichier', de='Datei', es='Archivo', ja='ファイル', zh='文件'),
    'Open the data folder': dict(fr='Ouvrir le dossier des données', de='Datenordner öffnen', es='Abrir la carpeta de datos',
                                 ja='データフォルダを開く', zh='打开数据文件夹'),
    'Choose the data folder…': dict(fr='Choisir le dossier des données…', de='Datenordner wählen…', es='Elegir la carpeta de datos…',
                                    ja='データフォルダを選ぶ…', zh='选择数据文件夹…'),
    'Quit': dict(fr='Quitter', de='Beenden', es='Salir', ja='終了', zh='退出'),
    'Language': dict(fr='Langue', de='Sprache', es='Idioma', ja='言語', zh='语言'),
    'Help': dict(fr='Aide', de='Hilfe', es='Ayuda', ja='ヘルプ', zh='帮助'),
    'Manual': dict(fr='Manuel', de='Handbuch', es='Manual', ja='マニュアル', zh='手册'),
    'The paper (Zenodo)': dict(fr='L\'article (Zenodo)', de='Der Artikel (Zenodo)', es='El artículo (Zenodo)', ja='論文（Zenodo）', zh='论文（Zenodo）'),
    'Discord': dict(fr='Discord', de='Discord', es='Discord', ja='Discord', zh='Discord'),
    'Licence': dict(fr='Licence', de='Lizenz', es='Licencia', ja='ライセンス', zh='许可证'),
    'About': dict(fr='À propos', de='Über', es='Acerca de', ja='このキットについて', zh='关于'),
    'Look and play': dict(fr='Regarder et jouer', de='Ansehen und spielen', es='Mirar y jugar', ja='見る・遊ぶ', zh='观察与游戏'),
    'The worlds of the paper, the mouse only, and the game.': dict(
        fr='Les mondes de l\'article, à la souris seulement, et le jeu.', de='Die Welten des Artikels, nur mit der Maus, und das Spiel.',
        es='Los mundos del artículo, solo con el ratón, y el juego.', ja='論文の世界をマウスだけで、そしてゲーム。', zh='论文中的世界，只用鼠标，还有游戏。'),
    'Check the kit': dict(fr='Vérifier le kit', de='Kit prüfen', es='Comprobar el kit', ja='キットを検証', zh='检查套件'),
    'Study 6 in miniature, a few minutes.': dict(fr='L\'étude 6 en miniature, quelques minutes.', de='Studie 6 im Kleinen, einige Minuten.',
                                                 es='El estudio 6 en miniatura, unos minutos.', ja='小さな研究6、数分。', zh='微缩版研究 6，几分钟。'),
    'Study 6, exactly': dict(fr='Étude 6 à l\'identique', de='Studie 6, genau', es='Estudio 6, idéntico', ja='研究6をそのまま', zh='完全重做研究 6'),
    'Same seeds, same key, to the verdict. About 2 to 3 hours.': dict(
        fr='Mêmes graines, même clé, jusqu\'au verdict. Environ 2 à 3 heures.', de='Gleiche Seeds, gleicher Schlüssel, bis zum Ergebnis. Etwa 2 bis 3 Stunden.',
        es='Mismas semillas, misma clave, hasta el veredicto. Unas 2 a 3 horas.', ja='同じシード、同じ鍵で判定まで。約2〜3時間。',
        zh='相同的种子、相同的密钥，直到结论。约 2 到 3 小时。'),
    'Study 6 on new seeds': dict(fr='Étude 6 sur de nouvelles graines', de='Studie 6 mit neuen Seeds', es='Estudio 6 con semillas nuevas',
                                 ja='新しいシードで研究6', zh='用新种子做研究 6'),
    'Your master seed; exploratory. About 2 to 3 hours for 2 seeds per physics.': dict(
        fr='Votre graine maîtresse ; exploratoire. Environ 2 à 3 heures pour 2 graines par physique.',
        de='Ihr Master-Seed; explorativ. Etwa 2 bis 3 Stunden für 2 Seeds pro Physik.',
        es='Su semilla maestra; exploratorio. Unas 2 a 3 horas con 2 semillas por física.',
        ja='あなたのマスターシード、探索的。物理ごとに2シードで約2〜3時間。', zh='你自己的主种子；探索性。每种物理 2 个种子约 2 到 3 小时。'),
    'Master seed': dict(fr='Graine maîtresse', de='Master-Seed', es='Semilla maestra', ja='マスターシード', zh='主种子'),
    'Seeds per physics': dict(fr='Graines par physique', de='Seeds pro Physik', es='Semillas por física', ja='物理ごとのシード数', zh='每种物理的种子数'),
    'Film frames': dict(fr='Images pour un film', de='Filmbilder', es='Fotogramas para un vídeo', ja='映像用フレーム', zh='视频帧'),
    'Worlds that move and the views of the jar. About an hour.': dict(
        fr='Des mondes qui bougent et les vues du bocal. Environ une heure.', de='Welten in Bewegung und die Ansichten des Glases. Etwa eine Stunde.',
        es='Mundos que se mueven y las vistas del frasco. Una hora aproximadamente.', ja='動く世界と瓶のビュー。約1時間。', zh='运动的世界和罐子的视图。约一小时。'),
    'Pictures of the paper': dict(fr='Images de l\'article', de='Bilder des Artikels', es='Imágenes del artículo', ja='論文の画像', zh='论文图像'),
    'The capture run of the paper. A few minutes.': dict(fr='La capture de l\'article. Quelques minutes.', de='Die Aufnahme des Artikels. Einige Minuten.',
                                                         es='La captura del artículo. Unos minutos.', ja='論文のキャプチャ。数分。', zh='论文的采集。几分钟。'),
    'Web page to host yourself': dict(fr='Page web à héberger vous-même', de='Webseite zum selbst Hosten', es='Página web para alojar usted mismo',
                                      ja='自分で公開するウェブページ', zh='自行托管的网页'),
    'Turn a film capture into a page any web host can serve.': dict(
        fr='Transforme une capture de film en une page que tout hébergeur peut servir.',
        de='Macht aus einer Filmaufnahme eine Seite, die jeder Webhost ausliefern kann.',
        es='Convierte una captura de vídeo en una página que cualquier alojamiento puede servir.',
        ja='映像キャプチャを、どのウェブホストでも配信できるページにします。', zh='把视频采集变成任何网站主机都能提供的网页。'),
    'Export a study to CSV': dict(fr='Exporter une étude en CSV', de='Studie als CSV exportieren', es='Exportar un estudio a CSV',
                                  ja='研究をCSVに書き出す', zh='把研究导出为 CSV'),
    'Every number of a finished study, for any spreadsheet.': dict(
        fr='Chaque nombre d\'une étude finie, pour tout tableur.', de='Jede Zahl einer fertigen Studie, für jede Tabellenkalkulation.',
        es='Cada número de un estudio terminado, para cualquier hoja de cálculo.', ja='終わった研究のすべての数値を表計算ソフト用に。',
        zh='已完成研究的每个数字，可用于任何电子表格。'),
    'Check a game': dict(fr='Vérifier une partie', de='Ein Spiel prüfen', es='Comprobar una partida', ja='ゲームを検証', zh='核验一局游戏'),
    'Replay a game file and check its score and fingerprint.': dict(
        fr='Rejoue un fichier de partie et vérifie son score et son empreinte.', de='Spielt eine Spieldatei nach und prüft Punkte und Fingerabdruck.',
        es='Reproduce un archivo de partida y comprueba su puntuación y su huella.', ja='ゲームファイルを再生し、スコアとフィンガープリントを検証します。',
        zh='重放游戏文件，核验其得分和指纹。'),
    'Start': dict(fr='Lancer', de='Starten', es='Iniciar', ja='開始', zh='开始'),
    'Stop': dict(fr='Arrêter', de='Stoppen', es='Detener', ja='停止', zh='停止'),
    'Running: {w}': dict(fr='En cours : {w}', de='Läuft: {w}', es='En curso: {w}', ja='実行中：{w}', zh='运行中：{w}'),
    'Finished: {w}': dict(fr='Fini : {w}', de='Fertig: {w}', es='Terminado: {w}', ja='完了：{w}', zh='已完成：{w}'),
    'Stopped: {w} (it resumes where it was when started again)': dict(
        fr='Arrêté : {w} (reprend où il en était si on relance)', de='Gestoppt: {w} (setzt beim nächsten Start fort)',
        es='Detenido: {w} (continúa donde estaba al volver a iniciar)', ja='停止：{w}（再開すると続きから）', zh='已停止：{w}（再次启动会接着运行）'),
    'Data folder: {p}': dict(fr='Dossier des données : {p}', de='Datenordner: {p}', es='Carpeta de datos: {p}', ja='データフォルダ：{p}', zh='数据文件夹：{p}'),
    'Choose a film capture folder (capture_film_…)': dict(
        fr='Choisir un dossier de capture de film (capture_film_…)', de='Einen Filmaufnahme-Ordner wählen (capture_film_…)',
        es='Elegir una carpeta de captura de vídeo (capture_film_…)', ja='映像キャプチャのフォルダを選ぶ (capture_film_…)', zh='选择视频采集文件夹 (capture_film_…)'),
    'Choose a finished study folder': dict(fr='Choisir le dossier d\'une étude finie', de='Ordner einer fertigen Studie wählen',
                                           es='Elegir la carpeta de un estudio terminado', ja='終わった研究のフォルダを選ぶ', zh='选择已完成研究的文件夹'),
    'Choose a game file (partie_….json)': dict(fr='Choisir un fichier de partie (partie_….json)', de='Eine Spieldatei wählen (partie_….json)',
                                               es='Elegir un archivo de partida (partie_….json)', ja='ゲームファイルを選ぶ (partie_….json)', zh='选择游戏文件 (partie_….json)'),
    'One task at a time: stop the running one first.': dict(
        fr='Une tâche à la fois : arrêtez d\'abord celle en cours.', de='Eine Aufgabe nach der anderen: zuerst die laufende stoppen.',
        es='Una tarea a la vez: detenga primero la que está en curso.', ja='一度に一つの作業だけ：まず実行中のものを止めてください。',
        zh='一次只能运行一个任务：请先停止正在运行的任务。'),
    'The language changes when the window opens again.': dict(
        fr='La langue change à la prochaine ouverture de la fenêtre.', de='Die Sprache ändert sich beim nächsten Öffnen des Fensters.',
        es='El idioma cambia la próxima vez que se abra la ventana.', ja='言語は次にウィンドウを開いたときに変わります。', zh='语言将在下次打开窗口时更改。'),
    # ---- settings ----
    'Settings': dict(fr='Réglages', de='Einstellungen', es='Ajustes', ja='設定', zh='设置'),
    'Settings…': dict(fr='Réglages…', de='Einstellungen…', es='Ajustes…', ja='設定…', zh='设置…'),
    'Look of the pictures (window, kept pictures, web pages)': dict(
        fr='Aspect des images (fenêtre, images gardées, pages web)', de='Aussehen der Bilder (Fenster, gespeicherte Bilder, Webseiten)',
        es='Aspecto de las imágenes (ventana, imágenes guardadas, páginas web)', ja='画像の見た目（ウィンドウ、保存画像、ウェブページ）',
        zh='图像外观（窗口、保存的图像、网页）'),
    'Background': dict(fr='Fond', de='Hintergrund', es='Fondo', ja='背景', zh='背景'),
    'light': dict(fr='clair', de='hell', es='claro', ja='明るい', zh='浅色'),
    'dark': dict(fr='sombre', de='dunkel', es='oscuro', ja='暗い', zh='深色'),
    'Lines between colours': dict(fr='Traits entre les couleurs', de='Linien zwischen Farben', es='Líneas entre colores',
                                  ja='色の境界線', zh='颜色之间的线条'),
    'Colour strength': dict(fr='Force des couleurs', de='Farbstärke', es='Intensidad del color', ja='色の強さ', zh='颜色强度'),
    'Shading of kept pictures': dict(fr='Ombrage des images gardées', de='Schattierung gespeicherter Bilder', es='Sombreado de las imágenes guardadas',
                                     ja='保存画像の陰影', zh='保存图像的阴影'),
    'fine': dict(fr='fin', de='fein', es='fino', ja='細かい', zh='精细'),
    'very fine': dict(fr='très fin', de='sehr fein', es='muy fino', ja='とても細かい', zh='很精细'),
    'finest (slow)': dict(fr='minutieux (lent)', de='am feinsten (langsam)', es='el más fino (lento)', ja='最高（遅い）', zh='最精细（慢）'),
    'Save': dict(fr='Enregistrer', de='Speichern', es='Guardar', ja='保存', zh='保存'),
    'Cancel': dict(fr='Annuler', de='Abbrechen', es='Cancelar', ja='キャンセル', zh='取消'),
    'Settings saved. Windows opened from now on use them.': dict(
        fr='Réglages enregistrés. Les fenêtres ouvertes à partir de maintenant les utilisent.',
        de='Einstellungen gespeichert. Ab jetzt geöffnete Fenster verwenden sie.',
        es='Ajustes guardados. Las ventanas que se abran a partir de ahora los usan.',
        ja='設定を保存しました。今後開くウィンドウで使われます。', zh='设置已保存。之后打开的窗口会使用它们。'),

}


def settings():
    take_earlier()
    try:
        return json.loads(CONFIG.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def save_settings(**changes):
    s = settings()
    s.update(changes)
    _write(s)
    return s


def language():
    lang = settings().get('langue')
    if lang in dict(LANGUAGES):
        return lang
    try:
        from PySide6.QtCore import QLocale
        sys_lang = QLocale.system().name()[:2]
        return sys_lang if sys_lang in dict(LANGUAGES) else 'en'
    except ImportError:
        return 'en'


_LANG = None


def t(text):
    """The kit's texts go through the same IDs as the lab's since 1.22.0 (i18n.py): the chosen variant first, then
    the table above, then the English text."""
    global _LANG
    from .i18n import kit_id, tr
    out = tr(kit_id(text), text)
    if out != text:
        return out
    if _LANG is None:
        _LANG = language()
    return text if _LANG == 'en' else T.get(text, {}).get(_LANG, text)
