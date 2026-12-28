"""Noms de pistes, tags XML et comparaison à l'état vise (aucun outil externe requis)."""

import io
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from libraries.video import episodetags, mkv, movietags
def piste(kind, **props):
    return {"type": kind, "codec": props.pop("codec", ""), "properties": props}


class TestNomProvisoire(unittest.TestCase):
    def test_le_nom_provisoire_n_est_plus_un_mkv(self):
        # Sous ce nom, aucun script ne prend le fichier pour un film : ni les `*.mkv` de Verify_Mkv, ni les extensions de Metadata.
        partiel = mkv.partial_path(Path("D:/Films/Le Film.mkv"))
        self.assertEqual(partiel, Path("D:/Films/Le Film.mkv.part"))
        self.assertNotEqual(partiel.suffix.lower(), ".mkv")


class TestNomsDePistes(unittest.TestCase):
    def test_audio_codec_canaux_debit(self):
        tr = piste("audio", codec="E-AC-3", audio_channels=6)
        tr["_bitrate_kbps"] = 640
        self.assertEqual(mkv.audio_track_name(tr), "E-AC-3 5.1 640 kb/s")

    def test_audio_sans_debit_connu(self):
        self.assertEqual(mkv.audio_track_name(piste("audio", codec="AAC", audio_channels=2)), "AAC 2.0")

    def test_audio_canaux_inhabituels(self):
        self.assertEqual(mkv.audio_track_name(piste("audio", codec="DTS", audio_channels=12)), "DTS 12ch")

    def test_audiodescription_etiquetee(self):
        # "Text descriptions" accompagne souvent le drapeau malvoyant, mais parle de texte : il n'ajoute rien au nom d'une piste audio.
        tr = piste("audio", codec="E-AC-3", audio_channels=6, flag_visual_impaired=True, flag_text_descriptions=True)
        tr["_bitrate_kbps"] = 640
        self.assertEqual(mkv.audio_track_name(tr), "E-AC-3 5.1 640 kb/s AD")

    def test_commentaire_etiquete(self):
        self.assertEqual(mkv.audio_track_name(piste("audio", codec="AC-3", audio_channels=2, flag_commentary=True)), "AC-3 2.0 Commentary")

    def test_langue_originale_ne_change_pas_le_nom(self):
        self.assertEqual(mkv.audio_track_name(piste("audio", codec="AAC", audio_channels=2, flag_original=True)), "AAC 2.0")

    def test_sous_titres_sans_drapeau(self):
        self.assertEqual(mkv.subtitle_track_name(piste("subtitles")), "Full")

    def test_sous_titres_drapeaux_actifs(self):
        tr = piste("subtitles", forced_track=True, flag_hearing_impaired=True)
        self.assertEqual(mkv.subtitle_track_name(tr), "Forced SDH")

    def test_selecteurs_numerotes_par_type(self):
        info = {"tracks": [piste("video"), piste("audio"), piste("subtitles"), piste("audio"), piste("subtitles")]}
        audios, subs = mkv.track_selectors(info)
        self.assertEqual([s for s, _ in audios], ["a1", "a2"])
        self.assertEqual([s for s, _ in subs], ["s1", "s2"])

    def test_piste_par_defaut_est_la_francaise(self):
        info = {"tracks": [piste("audio", language="eng"), piste("audio", language="fre")]}
        audios, _ = mkv.track_selectors(info)
        self.assertEqual(mkv.primary_audio_sel(audios), "a2")

    def test_piste_par_defaut_a_defaut_la_premiere(self):
        info = {"tracks": [piste("audio", language="eng"), piste("audio", language="jpn")]}
        audios, _ = mkv.track_selectors(info)
        self.assertEqual(mkv.primary_audio_sel(audios), "a1")

    def test_piste_par_defaut_jamais_l_audiodescription(self):
        info = {"tracks": [piste("audio", language="fre", flag_visual_impaired=True), piste("audio", language="fre"), piste("audio", language="eng")]}
        audios, _ = mkv.track_selectors(info)
        self.assertEqual(mkv.primary_audio_sel(audios), "a2")

    def test_piste_par_defaut_jamais_le_commentaire(self):
        info = {"tracks": [piste("audio", language="eng", flag_commentary=True), piste("audio", language="eng")]}
        audios, _ = mkv.track_selectors(info)
        self.assertEqual(mkv.primary_audio_sel(audios), "a2")

    def test_piste_par_defaut_quand_toutes_sont_etiquetees(self):
        info = {"tracks": [piste("audio", language="eng", flag_commentary=True), piste("audio", language="fre", flag_visual_impaired=True)]}
        audios, _ = mkv.track_selectors(info)
        self.assertEqual(mkv.primary_audio_sel(audios), "a2")


FORCE, SDH = "forced_track", "flag_hearing_impaired"


class TestDrapeauxDeduitsDuNom(unittest.TestCase):
    """Quand le nom dit ce que les drapeaux taisent, on pose le drapeau."""

    opts = mkv.Options(cover=False, date=False, stats=False)

    def subs(self, *pistes):
        return mkv.track_selectors({"tracks": list(pistes)})[1]

    def deduits(self, subs):
        """{sélecteur: drapeaux à poser} tels que le script les calcule."""
        return {sel: aj for sel, _, aj in mkv.subtitle_targets(subs, self.opts) if aj}

    def test_nom_force_pose_le_drapeau(self):
        # Régression : la piste devenait "Full" à côté de la piste complète, elle aussi "Full" - deux noms identiques, l'information perdue.
        subs = self.subs(piste("subtitles", language="fre", track_name="Français forcé"), piste("subtitles", language="fre", track_name="Français complet"))
        self.assertEqual(self.deduits(subs), {"s1": {FORCE}})
        self.assertEqual(mkv.subtitle_track_name(subs[0][1], {FORCE}), "Forced")
        self.assertEqual(mkv.subtitle_track_name(subs[1][1]), "Full")

    def test_nom_sdh_pose_le_drapeau(self):
        # Même défaut, symétrique : "English SDH" sans le drapeau malentendant devenait "Full" à côté de "English full", lui aussi "Full".
        subs = self.subs(piste("subtitles", language="eng", track_name="English full"), piste("subtitles", language="eng", track_name="English SDH"))
        self.assertEqual(self.deduits(subs), {"s2": {SDH}})
        self.assertEqual(mkv.subtitle_track_name(subs[1][1], {SDH}), "SDH")

    def test_malentendant_ecrit_en_toutes_lettres(self):
        subs = self.subs(piste("subtitles", language="fre", track_name="Français malentendants"))
        self.assertEqual(self.deduits(subs), {"s1": {SDH}})

    def test_les_deux_drapeaux_a_la_fois(self):
        subs = self.subs(piste("subtitles", language="fre", track_name="Français forcé SDH"))
        self.assertEqual(self.deduits(subs), {"s1": {FORCE, SDH}})
        self.assertEqual(mkv.subtitle_track_name(subs[0][1], {FORCE, SDH}), "Forced SDH")

    def test_rien_dans_une_langue_qui_declare_deja_le_drapeau(self):
        # là où il existe, la situation est déclarée : un nom ne la contredit pas, et un second forced ferait choisir le lecteur au hasard.
        subs = self.subs(piste("subtitles", language="fre", forced_track=True, track_name="forced colored"), piste("subtitles", language="fre", track_name="Français forcé"))
        self.assertEqual(self.deduits(subs), {})

    def test_mais_une_autre_langue_reste_libre(self):
        # Une piste forcée anglaise ne dit rien de la française.
        subs = self.subs(piste("subtitles", language="eng", forced_track=True, track_name="English forced"), piste("subtitles", language="fre", track_name="Français forcé"))
        self.assertEqual(self.deduits(subs), {"s2": {FORCE}})

    def test_une_seule_piste_par_langue(self):
        subs = self.subs(piste("subtitles", language="fre", track_name="Français forcé"), piste("subtitles", language="fre", track_name="forcé colored"))
        self.assertEqual(self.deduits(subs), {"s1": {FORCE}})

    def test_nom_muet_ne_deduit_rien(self):
        subs = self.subs(piste("subtitles", language="fre", track_name="Français complet"), piste("subtitles", language="eng", track_name="English full"))
        self.assertEqual(self.deduits(subs), {})

    def test_nom_qui_annonce_un_force(self):
        noms = ["French (Forced)", "Forcé", "Forc\u0065\u0301", "[forced]", "Forced_Subs", "forced.sdh", "Francais force", "FR - Force", "Forcée", "Forcés", "Forcées",
                "FORCED", "Forced Narrative", "semi-forced", "Cannon forced", "ForcedSubs", "ForcedSigns", "ForcedFR", "ForceSDH", "Forcesubs", "VF_Forced", "French_Forced"]
        for nom in noms:
            with self.subTest(nom=nom):
                self.assertIn(FORCE, self.deduits(self.subs(piste("subtitles", language="fre", track_name=nom))).get("s1", set()))

    def test_nom_qui_nie_le_force_ne_pose_pas_le_drapeau(self):
        # Régression : "\bforc[eé]" prenait la négation pour l'annonce, et une piste complète devenait "Forced".
        noms = ["French [Non-forced]", "Non forcé", "Non-forcé", "Not forced", "Unforced", "Un-forced", "nonforced", "Non.forced", "Non - forced", "Non  forced",
                "Non_forced", "No forced", "Pas forcé", "Sans forcé", "Complet (pas forcé)", "UnforcedSubs", "Forces spéciales", "Forcément", "Forc\u0065\u0301ment", "Forcer", "Forcing"]
        for nom in noms:
            with self.subTest(nom=nom):
                subs = self.subs(piste("subtitles", language="fre", track_name=nom))
                self.assertEqual(self.deduits(subs), {})
                self.assertEqual(mkv.track_conflicts({"tracks": [piste("subtitles", language="fre", track_name=nom)]}, self.opts), [])

    def test_nom_qui_annonce_un_malentendant(self):
        for nom in ["English SDH", "Français malentendants", "FR (SDH)", "sdh", "Malentendant", "Canon SDH", "Non forcé SDH", "SDH (non SDH)", "Non SDH SDH"]:
            with self.subTest(nom=nom):
                self.assertEqual(self.deduits(self.subs(piste("subtitles", language="fre", track_name=nom))), {"s1": {SDH}})

    def test_nom_qui_nie_le_malentendant_ne_pose_pas_le_drapeau(self):
        # Régression : "Non SDH" recevait le drapeau malentendant, et une piste complète devenait "SDH".
        for nom in ["Non SDH", "Non-SDH", "non_sdh", "Full (non SDH)", "No SDH", "Not SDH", "Sans SDH", "Pas malentendants", "Français non malentendants", "Français complet"]:
            with self.subTest(nom=nom):
                self.assertEqual(self.deduits(self.subs(piste("subtitles", language="fre", track_name=nom))), {})
                self.assertEqual(mkv.track_conflicts({"tracks": [piste("subtitles", language="fre", track_name=nom)]}, self.opts), [])

    def test_no_flags_s_abstient(self):
        subs = self.subs(piste("subtitles", language="fre", track_name="Français forcé"))
        sans = mkv.Options(cover=False, date=False, stats=False, flags=False)
        self.assertEqual([aj for _, _, aj in mkv.subtitle_targets(subs, sans)], [set()])
        self.assertEqual(self.deduits(subs), {"s1": {FORCE}})

    def test_verify_reclame_le_drapeau(self):
        # Sans cet écart, --skip-done sauterait le fichier à corriger.
        info = {"container": {"properties": {"title": "X"}}, "tracks": [piste("subtitles", language="eng", track_name="English SDH")]}
        diffs = [lbl for lbl, ok, _ in mkv.verify(info, mkv.Target(title="X"), self.opts) if not ok]
        self.assertIn("st s1 sdh", diffs)

    def test_ecriture_pose_les_drapeaux_et_le_nom(self):
        vu = {}

        def run(cmd, **kwargs):
            vu["cmd"] = cmd
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        info = {"tracks": [piste("subtitles", language="eng", track_name="English full SDH")]}
        with mock.patch.object(mkv.subprocess, "run", run):
            code, _ = mkv.write("film.mkv", info, mkv.Target(title="X", tags_xml="<Tags/>"), self.opts, None)
        self.assertEqual(code, 0)
        self.assertIn("flag-hearing-impaired=1", vu["cmd"])
        self.assertIn("name=SDH", vu["cmd"])

    def test_second_passage_ne_change_plus_rien(self):
        # Idempotence : le drapeau posé, le nom en découle de lui-même.
        info = {"container": {"properties": {"title": "X"}}, "tracks": [piste("subtitles", language="fre", forced_track=True, track_name="Forced")]}
        self.assertTrue(mkv.is_conform(info, mkv.Target(title="X"), self.opts))

class TestPistesAmbigues(unittest.TestCase):
    """Ce qui fait rendre la main : une information que le renommage effacerait."""

    opts = mkv.Options(cover=False, date=False, stats=False)

    def conflits(self, *pistes, opts=None):
        return mkv.track_conflicts({"tracks": list(pistes)}, opts or self.opts)

    def test_forced_non_transposable_et_noms_en_double(self):
        # L état exact d Aquaman : une piste forcée déclarée, une deuxième qui ne l est que par son nom, et la complète. Les deux dernières deviendraient "Full" toutes les deux.
        raisons = self.conflits(piste("subtitles", language="fre", forced_track=True, track_name="forced colored"), piste("subtitles", language="fre", track_name="Français forcé"), piste("subtitles", language="fre", track_name="Français complet"))
        self.assertEqual(len(raisons), 2)
        self.assertIn("st s2 : le nom l'annonce", raisons[0])
        self.assertIn("st s1 porte déjà le drapeau", raisons[0])
        self.assertIn("st s2 et st s3 [fr]", raisons[1])
        self.assertIn("Full", raisons[1])

    def test_deux_sous_titres_indistinguables(self):
        # L état exact de Catwoman : deux pistes anglaises que rien ne sépare.
        raisons = self.conflits(piste("subtitles", language="eng", track_name="English"), piste("subtitles", language="eng", track_name="English"))
        self.assertEqual(len(raisons), 1)
        self.assertIn("st s1 et st s2 [en]", raisons[0])

    def test_deux_audio_de_meme_langue_et_meme_qualite(self):
        raisons = self.conflits(piste("audio", language="fre", codec="AC-3", audio_channels=6), piste("audio", language="fre", codec="AC-3", audio_channels=6))
        self.assertIn("audio a1 et audio a2 [fr]", raisons[0])

    def test_audiodescription_distincte_de_la_piste_qu_elle_double(self):
        # L'état exact de Projet Dernière Chance : deux pistes anglaises E-AC-3 5.1 à 640 kb/s, dont une audiodescription que ses drapeaux déclarent. Les deux devenaient "E-AC-3 5.1 640 kb/s", et le film n'était pas traité.
        ad = piste("audio", language="eng", codec="E-AC-3", audio_channels=6, flag_visual_impaired=True, flag_text_descriptions=True, track_name="Descriptive")
        self.assertEqual(self.conflits(piste("audio", language="eng", codec="E-AC-3", audio_channels=6), ad), [])

    def test_langues_differentes_ne_se_marchent_pas_dessus(self):
        self.assertEqual(self.conflits(piste("audio", language="fre", codec="AC-3", audio_channels=6), piste("audio", language="eng", codec="AC-3", audio_channels=6), piste("subtitles", language="fre", track_name="Français complet"), piste("subtitles", language="eng", track_name="English full")), [])

    def test_fichier_sain(self):
        # Le cas courant : un force sans drapeau (qu on posera) et une complète.
        self.assertEqual(self.conflits(piste("subtitles", language="fre", track_name="Français forcé"), piste("subtitles", language="fre", track_name="Français complet")), [])

    def test_no_flags_rend_le_nom_force_intransposable(self):
        sans = mkv.Options(cover=False, date=False, stats=False, flags=False)
        raisons = self.conflits(piste("subtitles", language="fre", track_name="Français forcé"), opts=sans)
        self.assertIn("--no-flags", raisons[0])

    def test_sans_renommage_rien_a_signaler(self):
        muet = mkv.Options(cover=False, date=False, stats=False, audio_names=False, sub_names=False)
        self.assertEqual(self.conflits(piste("subtitles", language="eng", track_name="English"), piste("subtitles", language="eng", track_name="English"), opts=muet), [])

    def test_fichier_illisible(self):
        self.assertEqual(mkv.track_conflicts(None, self.opts), [])

class TestIdentifiantDansLeFichier(unittest.TestCase):
    """L identifiant TMDB inscrit dans le .mkv : écrit, relu, et pas paye pour rien."""

    def test_valeur_au_format_matroska(self):
        # Matroska normalise ce tag : "movie/1234", pas "1234".
        self.assertEqual(mkv.tmdb_value(314), "movie/314")

    def test_relecture(self):
        self.assertEqual(mkv.tmdb_id({(50, "TMDB", "movie/314")}), "314")

    def test_relecture_d_un_identifiant_nu(self):
        # Tolère la forme sans préfixe, qu écrivent d autres outils.
        self.assertEqual(mkv.tmdb_id({(50, "TMDB", "314")}), "314")

    def test_un_identifiant_de_serie_n_est_pas_un_film(self):
        self.assertIsNone(mkv.tmdb_id({(50, "TMDB", "tv/1396")}))

    def test_sans_identifiant(self):
        self.assertIsNone(mkv.tmdb_id({(50, "TITLE", "Catwoman")}))
        self.assertIsNone(mkv.tmdb_id(None))

    def test_presence_de_tags_annoncee_par_mkvmerge(self):
        self.assertTrue(mkv.has_tags({"global_tags": [{"num_entries": 2}]}))
        self.assertFalse(mkv.has_tags({"global_tags": []}))
        self.assertFalse(mkv.has_tags(None))

    def lire(self, info):
        """Lance inspect en notant si mkvextract a été appele."""
        appels = []
        with mock.patch.object(mkv, "identify", lambda p: (info, "")):
            with mock.patch.object(mkv, "read_tags", lambda p: appels.append(p) or {(50, "TMDB", "movie/9")}):
                lecture = mkv.inspect("film.mkv", with_probe=False)
        return lecture, appels

    def test_aucune_relecture_si_le_fichier_n_a_pas_de_tags(self):
        # Le coût du feature : un mkvextract par fichier. Sur une médiathèque jamais étiquetée, il ne doit jamais être lance.
        lecture, appels = self.lire({"global_tags": [], "tracks": []})
        self.assertEqual(appels, [])
        self.assertIsNone(lecture.tags)

    def test_relecture_quand_le_fichier_declare_des_tags(self):
        lecture, appels = self.lire({"global_tags": [{"num_entries": 3}], "tracks": []})
        self.assertEqual(len(appels), 1)
        self.assertEqual(mkv.tmdb_id(lecture.tags), "9")

class TestTagsXML(unittest.TestCase):
    def test_document_bien_forme_et_echappe(self):
        xml = mkv.tags_document([mkv.tag_block(50, [mkv.simple("TITLE", "Rock & <Roll>")])])
        root = ElementTree.fromstring(xml)
        self.assertEqual(root.tag, "Tags")
        self.assertEqual(root.find("./Tag/Simple/String").text, "Rock & <Roll>")
        self.assertEqual(root.find("./Tag/Targets/TargetTypeValue").text, "50")

    def test_apostrophes_et_guillemets_ecrits_droits(self):
        # TMDB écrit souvent l'apostrophe et les guillemets courbes : un seul jeu de caractères dans les tags, comme pour la musique.
        courbe, ouvrant, fermant, droit = chr(0x2019), chr(0x201C), chr(0x201D), chr(0x22)
        xml = mkv.tags_document([mkv.tag_block(50, [mkv.simple("SYNOPSIS", f"L{courbe}île {ouvrant}secrète{fermant}")])])
        self.assertEqual(ElementTree.fromstring(xml).find("./Tag/Simple/String").text, f"L'île {droit}secrète{droit}")

    def test_titre_du_conteneur_ecrit_droit_et_compare_tel_quel(self):
        courbe = chr(0x2019)
        cible = mkv.Target(title=f"L{courbe}île")
        self.assertEqual(cible.title, "L'île")
        # Un fichier déjà étiqueté avec l'apostrophe courbe n'est plus conforme : --verify le signale, le passage suivant le réécrit.
        deja = {"container": {"properties": {"title": f"L{courbe}île"}}}
        self.assertIn(("titre", False, f"L{courbe}île"), mkv.verify(deja, cible, mkv.Options(cover=False, date=False)))
        droit = {"container": {"properties": {"title": "L'île"}}}
        self.assertIn(("titre", True, "L'île"), mkv.verify(droit, cible, mkv.Options(cover=False, date=False)))

    def test_credits_sans_doublon_et_plafonnes(self):
        crew = [{"name": "A", "job": "Director", "department": "Directing"}, {"name": "A", "job": "Director", "department": "Directing"}, {"name": "B", "department": "Writing"}]
        cast = [{"name": f"Acteur{i}", "character": f"Role{i}"} for i in range(5)]
        lines = mkv.credits_lines(crew, cast, max_actors=2)
        self.assertEqual(sum("DIRECTOR" in x for x in lines), 1)
        self.assertEqual(sum("WRITTEN_BY" in x for x in lines), 1)
        self.assertEqual(sum("ACTOR" in x for x in lines), 2)
        self.assertIn("Acteur0 (Role0)", lines[2])

    def test_credits_plafonnes_a_50_acteurs_par_defaut_dans_l_ordre_tmdb(self):
        # Movie 43 (TMDB 87818) compte 102 acteurs : Gerard Butler (rang 28), Halle Berry (31), Seth MacFarlane (40) doivent être écrits.
        cast = [{"id": i + 1, "name": f"Acteur{i}", "character": f"Role{i}"} for i in range(60)]
        acteurs = [x for x in mkv.credits_lines([], cast) if "ACTOR" in x]
        self.assertEqual(mkv.MAX_ACTORS, 50)
        self.assertEqual(len(acteurs), 50)
        self.assertIn("Acteur0 (Role0)", acteurs[0])
        self.assertIn("Acteur49 (Role49)", acteurs[-1])
        self.assertTrue(all(f"person/{i + 1}<" in x for i, x in enumerate(acteurs)))

    def test_films_et_episodes_gardent_50_acteurs(self):
        cast = [{"id": i, "name": f"Acteur{i}", "character": f"Role{i}"} for i in range(60)]
        film = movietags.build_movie_tags_xml({"title": "F", "credits": {"cast": cast}})
        episode = episodetags.build_tags_xml({}, {"name": "E", "guest_stars": cast}, "")
        for xml in (film, episode):
            self.assertEqual(sum(1 for t in mkv.parse_tags(xml) if t[1] == "ACTOR"), 50)

    def test_credits_portent_l_id_tmdb_de_la_personne(self):
        crew = [{"id": 11, "name": "A", "job": "Director", "department": "Directing"}, {"id": 99, "name": "A", "job": "Director", "department": "Directing"},
                {"id": 12, "name": "B", "job": "Writer", "department": "Writing"}]
        cast = [{"id": 13, "name": "C", "character": "Role"}, {"name": "Sans id"}]
        xml = mkv.tags_document([mkv.tag_block(50, mkv.credits_lines(crew, cast))])
        racine = ElementTree.fromstring(xml)
        self.assertEqual(racine.findtext(".//Simple[Name='DIRECTOR']/Simple[Name='TMDB']/String"), "person/11")   # la première occurrence
        self.assertEqual(racine.findtext(".//Simple[Name='WRITTEN_BY']/Simple[Name='TMDB']/String"), "person/12")
        acteurs = racine.findall(".//Simple[Name='ACTOR']")
        self.assertEqual([a.findtext("String") for a in acteurs], ["C (Role)", "Sans id"])   # la valeur de premier niveau ne change pas
        self.assertEqual(acteurs[0].findtext("Simple/String"), "person/13")
        self.assertIsNone(acteurs[1].find("Simple"))           # pas d'id, pas de fils

    def test_tags_fils_ranges_sous_le_nom_du_pere(self):
        xml = mkv.tags_document([mkv.tag_block(50, [mkv.simple("TMDB", "movie/9"), mkv.person_tag("ACTOR", "C (Role)", 13)])])
        tags = mkv.parse_tags(xml)
        self.assertEqual(tags, {(50, "TMDB", "movie/9"), (50, "ACTOR", "C (Role)"), (50, "ACTOR/TMDB", "person/13")})
        self.assertEqual(mkv.tmdb_id(tags), "9")               # l'id d'une personne n'est jamais pris pour celui du film

    def test_fichier_sans_id_de_personne_n_est_pas_conforme(self):
        # Un fichier étiqueté avant l'ajout des ids doit être réécrit : --skip-done ne doit pas le sauter.
        cible = mkv.tags_document([mkv.tag_block(50, [mkv.person_tag("ACTOR", "C (Role)", 13)])])
        ancien = mkv.tags_document([mkv.tag_block(50, [mkv.simple("ACTOR", "C (Role)")])])
        target = mkv.Target(title="X", tags_xml=cible)
        self.assertFalse(mkv._tags_check(target, mkv.parse_tags(ancien))[0][1])
        self.assertTrue(mkv._tags_check(target, mkv.parse_tags(cible))[0][1])


# Les tags tels que mkvextract les rend : un bloc de saga (70), un bloc de film (cible vide = 50), des blocs de piste (statistiques).
TAGS_RENDUS = chr(0xFEFF) + """<?xml version="1.0"?>
<!-- <!DOCTYPE Tags SYSTEM "matroskatags.dtd"> -->
<Tags>
  <Tag>
    <Targets><TargetTypeValue>70</TargetTypeValue></Targets>
    <Simple><Name>TITLE</Name><String>28… plus tard</String><TagLanguageIETF>und</TagLanguageIETF></Simple>
    <Simple><Name>PART_NUMBER</Name><String>3</String></Simple>
  </Tag>
  <Tag>
    <Targets />
    <Simple><Name>TITLE</Name><String>28 Ans plus tard</String><TagLanguageIETF>und</TagLanguageIETF></Simple>
    <Simple><Name>TMDB</Name><String>movie/1100988</String></Simple>
    <Simple><Name>SYNOPSIS</Name><String>Cela fait près de trente ans &amp; plus.</String></Simple>
    <Simple><Name>ACTOR</Name><String>Ralph Fiennes (Dr. Kelson)</String></Simple>
  </Tag>
  <Tag>
    <Targets><TrackUID>1876720192309631643</TrackUID></Targets>
    <Simple><Name>TITLE</Name><String>Statistique de piste</String></Simple>
    <Simple><Name>BPS</Name><String>576000</String></Simple>
  </Tag>
</Tags>
"""


class TestRetitle(unittest.TestCase):
    def test_seuls_les_titres_voulus_changent(self):
        xml, changes = mkv.retitle(TAGS_RENDUS, {50: "28 ans plus tard", 70: "28 jours"})
        self.assertEqual(changes, [(70, "28… plus tard", "28 jours"), (50, "28 Ans plus tard", "28 ans plus tard")])
        avant, apres = mkv.parse_tags(TAGS_RENDUS), mkv.parse_tags(xml)
        self.assertEqual(avant - apres, {(70, "TITLE", "28… plus tard"), (50, "TITLE", "28 Ans plus tard")})
        self.assertEqual(apres - avant, {(70, "TITLE", "28 jours"), (50, "TITLE", "28 ans plus tard")})

    def test_les_blocs_de_piste_sont_recopies_meme_avec_un_tag_title(self):
        xml, _ = mkv.retitle(TAGS_RENDUS, {50: "x", 70: "y"})
        racine = ElementTree.fromstring(xml)
        piste = [t for t in racine.findall("Tag") if t.find("Targets/TrackUID") is not None]
        self.assertEqual([(t.findtext("Simple/String")) for t in piste], ["Statistique de piste"])
        self.assertEqual(piste[0].findtext("Simple[Name='BPS']/String"), "576000")

    def test_tout_le_reste_est_recopie(self):
        xml, _ = mkv.retitle(TAGS_RENDUS, {50: "28 ans plus tard"})
        racine = ElementTree.fromstring(xml)
        self.assertEqual(racine.findtext(".//Simple[Name='TMDB']/String"), "movie/1100988")
        self.assertEqual(racine.findtext(".//Simple[Name='SYNOPSIS']/String"), "Cela fait près de trente ans & plus.")
        self.assertEqual(racine.findtext(".//Simple[Name='ACTOR']/String"), "Ralph Fiennes (Dr. Kelson)")
        self.assertEqual(racine.findtext(".//Simple[Name='PART_NUMBER']/String"), "3")
        self.assertEqual(len(racine.findall(".//TagLanguageIETF")), 2)

    def test_un_niveau_absent_de_wanted_n_est_pas_touche(self):
        xml, changes = mkv.retitle(TAGS_RENDUS, {50: "28 ans plus tard"})
        self.assertEqual([c[0] for c in changes], [50])
        self.assertIn((70, "TITLE", "28… plus tard"), mkv.parse_tags(xml))

    def test_rien_a_changer_rend_le_xml_d_origine(self):
        self.assertEqual(mkv.retitle(TAGS_RENDUS, {50: "28 Ans plus tard"}), (TAGS_RENDUS, []))
        self.assertEqual(mkv.retitle(TAGS_RENDUS, {}), (TAGS_RENDUS, []))

    def test_xml_illisible(self):
        self.assertEqual(mkv.retitle("pas du xml", {50: "x"}), ("pas du xml", []))
        self.assertEqual(mkv.retitle("", {50: "x"}), ("", []))

    def test_le_xml_rendu_se_relit_et_commence_par_sa_declaration(self):
        xml, _ = mkv.retitle(TAGS_RENDUS, {50: "28 ans plus tard"})
        self.assertTrue(xml.startswith('<?xml version="1.0" encoding="UTF-8"?>'))
        ElementTree.fromstring(xml.encode("utf-8"))

    def test_title_tags(self):
        self.assertEqual(mkv.title_tags(mkv.parse_tags(TAGS_RENDUS)), {70: "28… plus tard", 50: "28 Ans plus tard"})
        self.assertEqual(mkv.title_tags(None), {})
        self.assertEqual(mkv.title_tags({(60, "TITLE", "Saison 1"), (50, "SYNOPSIS", "x")}), {})


class TestEcritureDesTitres(unittest.TestCase):
    def ecrire(self, tags_xml, code=0):
        vu = {}

        def run(cmd, **kwargs):
            vu["cmd"], vu["cwd"] = cmd, kwargs.get("cwd")
            if tags_xml:
                vu["xml"] = (Path(kwargs["cwd"]) / "tags.xml").read_text(encoding="utf-8")
            return mock.Mock(returncode=code, stdout="", stderr="Erreur" if code else "")

        with mock.patch.object(mkv, "run_tool", run):
            return mkv.write_titles("film.mkv", "28 ans plus tard", tags_xml), vu

    def test_titre_seul_ne_touche_pas_aux_tags(self):
        (code, _), vu = self.ecrire("")
        self.assertEqual(code, 0)
        self.assertEqual(vu["cmd"][2:], ["--edit", "info", "--set", "title=28 ans plus tard"])
        self.assertNotIn("--tags", vu["cmd"])

    def test_titre_et_tags_en_un_seul_appel_sans_rien_d_autre(self):
        (code, _), vu = self.ecrire("<Tags/>")
        self.assertEqual(vu["cmd"][2:], ["--edit", "info", "--set", "title=28 ans plus tard", "--tags", "all:tags.xml"])
        self.assertEqual(vu["xml"], "<Tags/>")
        for option in ("--add-track-statistics-tags", "--add-attachment", "--edit track:a1", "date="):
            self.assertFalse(any(option in mot for mot in vu["cmd"]), option)

    def test_echec_et_outil_inutilisable(self):
        (code, message), _ = self.ecrire("", code=2)
        self.assertEqual((code, message), (2, "Erreur"))
        with mock.patch.object(mkv, "run_tool", side_effect=FileNotFoundError("mkvpropedit")):
            code, message = mkv.write_titles("film.mkv", "x", "")
        self.assertEqual(code, 1)
        self.assertIn("mkvpropedit inutilisable", message)


class TestVerification(unittest.TestCase):
    def setUp(self):
        self.opts = mkv.Options(cover=True, date=True, audio_names=True, sub_names=True, flags=True, stats=True, image_size="w780")
        self.info = {"container": {"properties": {"title": "Pilote", "date_utc": "2024-01-02T00:00:00Z"}}, "tracks": [piste("audio", codec="AAC", audio_channels=2, track_name="AAC 2.0")], "attachments": [{"file_name": "cover.jpg"}]}

    def test_fichier_conforme(self):
        target = mkv.Target(title="Pilote", date="2024-01-02", poster="/a.jpg")
        self.assertTrue(mkv.is_conform(self.info, target, self.opts))

    def test_titre_different_signale(self):
        target = mkv.Target(title="Autre", date="2024-01-02", poster="/a.jpg")
        diffs = [lbl for lbl, ok, _ in mkv.verify(self.info, target, self.opts) if not ok]
        self.assertEqual(diffs, ["titre"])

    def test_pas_de_jaquette_exigee_si_tmdb_n_en_a_pas(self):
        # Sans still_path cote TMDB, exiger une jaquette rendrait --skip-done inutile.
        info = dict(self.info, attachments=[])
        target = mkv.Target(title="Pilote", date="2024-01-02", poster=None)
        self.assertTrue(mkv.is_conform(info, target, self.opts))

    def test_options_depuis_les_drapeaux(self):
        class Args:
            no_cover = True
            no_date = False
            no_audio_names = False
            no_sub_names = True
            no_flags = False
            no_stats = True
            image_size = "w300"
        opts = mkv.Options.from_args(Args())
        self.assertEqual((opts.cover, opts.sub_names, opts.stats, opts.image_size), (False, False, False, "w300"))


class TestOutilsExternes(unittest.TestCase):
    """Comment la sortie de mkvmerge et de ffprobe est lue."""

    @staticmethod
    def _faux_run(stdout, stderr=""):
        def run(cmd, **kwargs):
            run.vu = kwargs
            return subprocess.CompletedProcess(cmd, 0, stdout=stdout, stderr=stderr)
        run.vu = {}
        return run

    def test_sortie_decodee_en_utf8(self):
        # Régression : sans encodage explicite, Python decode en cp1252 et un caractère absent de cette table (le trait d'union de "est-ce", U+2010) fait échouer la lecture dans un thread de subprocess.
        faux = self._faux_run('{"tracks": []}')
        with mock.patch.object(mkv.subprocess, "run", faux):
            mkv.identify("film.mkv")
        self.assertEqual(faux.vu.get("encoding"), "utf-8")
        self.assertEqual(faux.vu.get("errors"), "replace")

    def test_sortie_vide_ne_plante_pas(self):
        # C'est ainsi que se manifeste un échec de décodage : stdout à None, code de retour 0, aucune exception.
        faux = self._faux_run(None, None)
        with mock.patch.object(mkv.subprocess, "run", faux):
            info, note = mkv.identify("film.mkv")
            self.assertIsNone(info)
            self.assertIn("sortie vide", note)
            self.assertEqual(mkv.probe("film.mkv"), mkv.Probe())

    def test_json_inattendu_ignore(self):
        faux = self._faux_run("[]")
        with mock.patch.object(mkv.subprocess, "run", faux):
            self.assertEqual(mkv.probe("film.mkv"), mkv.Probe())

    def test_outil_absent_pendant_l_ecriture(self):
        # Régression : la disparition de mkvpropedit remontait en pile d'appels jusqu'à l'utilisateur, au lieu d'être comptée comme un échec d'écriture.
        def absent(cmd, **kwargs):
            raise FileNotFoundError(2, "introuvable", "mkvpropedit")

        with mock.patch.object(mkv.subprocess, "run", absent):
            code, msg = mkv.write("film.mkv", {"tracks": []}, mkv.Target(title="X", tags_xml="<Tags/>"), mkv.Options(cover=False, stats=False, flags=False), None)
        self.assertEqual(code, 1)
        self.assertIn("mkvpropedit", msg)

    def test_message_d_ecriture_sans_sortie(self):
        faux = self._faux_run(None, None)
        target = mkv.Target(title="X", tags_xml="<Tags/>")
        opts = mkv.Options(cover=False, stats=False, flags=False)
        with mock.patch.object(mkv.subprocess, "run", faux):
            code, msg = mkv.write("film.mkv", {"tracks": []}, target, opts, None)
        self.assertEqual((code, msg), (0, ""))


class TestLectureParallele(unittest.TestCase):
    def test_inspect_rend_info_probe_et_remarque(self):
        faux = TestOutilsExternes._faux_run('{"tracks": []}')
        with mock.patch.object(mkv.subprocess, "run", faux):
            lecture = mkv.inspect("film.mkv", with_probe=False)
        self.assertEqual((lecture.info, lecture.note), ({"tracks": []}, ""))
        self.assertEqual(lecture.probe, mkv.Probe())
        self.assertIsNone(lecture.tags)          # non demandes, donc non relus

    def test_inspect_all_couvre_tous_les_fichiers(self):
        faux = TestOutilsExternes._faux_run('{"tracks": []}')
        fichiers = [f"e{n}.mkv" for n in range(5)]
        with mock.patch.object(mkv.subprocess, "run", faux):
            lectures = mkv.inspect_all(fichiers, with_probe=False)
        self.assertEqual(sorted(lectures), sorted(fichiers))
        self.assertTrue(all(l.info == {"tracks": []} for l in lectures.values()))

    def test_inspect_all_sans_fichier(self):
        self.assertEqual(mkv.inspect_all([]), {})

    def test_remarques_rendues_et_non_imprimees(self):
        # C'est ce qui rend la lecture parallélisable sans entrelacer l'affichage.
        faux = TestOutilsExternes._faux_run(None, None)
        sortie = io.StringIO()
        with mock.patch.object(mkv.subprocess, "run", faux), redirect_stdout(sortie):
            lecture = mkv.inspect("film.mkv")
        self.assertNotEqual(lecture.note, "")
        self.assertEqual(sortie.getvalue(), "")


TAGS_ECRITS = """<?xml version="1.0"?>
<Tags>
  <Tag>
    <Targets><TargetTypeValue>70</TargetTypeValue></Targets>
    <Simple><Name>TITLE</Name><String>Iron Man - Saga</String></Simple>
  </Tag>
  <Tag>
    <Targets />
    <Simple><Name>TITLE</Name><String>Iron Man</String>
      <TagLanguageIETF>und</TagLanguageIETF></Simple>
    <Simple><Name>ACTOR</Name><String>R. Downey Jr.</String></Simple>
  </Tag>
  <Tag>
    <Targets><TrackUID>112689479983</TrackUID></Targets>
    <Simple><Name>BPS</Name><String>128000</String></Simple>
  </Tag>
</Tags>"""


class TestLectureDesTags(unittest.TestCase):
    def test_cible_absente_vaut_cinquante(self):
        # mkvpropedit omet TargetTypeValue quand il vaut 50, la valeur par défaut : sans cette équivalence, un fichier tout juste écrit paraîtrait différent.
        tags = mkv.parse_tags(TAGS_ECRITS)
        self.assertIn((50, "TITLE", "Iron Man"), tags)
        self.assertIn((70, "TITLE", "Iron Man - Saga"), tags)

    def test_tags_de_piste_ecartes(self):
        # Les statistiques de piste ne viennent pas de TMDB.
        self.assertNotIn((50, "BPS", "128000"), mkv.parse_tags(TAGS_ECRITS))
        self.assertEqual(len(mkv.parse_tags(TAGS_ECRITS)), 3)

    def test_bom_et_xml_casse(self):
        self.assertEqual(mkv.parse_tags("﻿" + TAGS_ECRITS), mkv.parse_tags(TAGS_ECRITS))
        self.assertEqual(mkv.parse_tags("<Tags><Tag>"), set())
        self.assertEqual(mkv.parse_tags(None), set())

    def test_aller_retour_avec_ce_qu_on_ecrit(self):
        xml = mkv.tags_document([mkv.tag_block(50, [mkv.simple("TITLE", "Tom & Jerry")]), mkv.tag_block(70, [mkv.simple("PART_NUMBER", 2)])])
        self.assertEqual(mkv.parse_tags(xml), {(50, "TITLE", "Tom & Jerry"), (70, "PART_NUMBER", "2")})

    def test_read_tags_passe_par_mkvextract(self):
        faux = TestOutilsExternes._faux_run(TAGS_ECRITS)
        with mock.patch.object(mkv.subprocess, "run", faux):
            tags = mkv.read_tags("film.mkv")
        self.assertEqual(len(tags), 3)


class TestVerificationDesTags(unittest.TestCase):
    def setUp(self):
        self.opts = mkv.Options(cover=False, date=False, audio_names=False, sub_names=False)
        self.target = mkv.Target(title="Iron Man", tags_xml=mkv.tags_document([mkv.tag_block(50, [mkv.simple("TITLE", "Iron Man"), mkv.simple("GENRE", "Action")])]))
        self.info = {"container": {"properties": {"title": "Iron Man"}}, "tracks": []}

    def resultat(self, tags):
        return dict((lbl, (ok, det)) for lbl, ok, det in mkv.verify(self.info, self.target, self.opts, tags))

    def test_tags_conformes(self):
        tags = mkv.parse_tags(self.target.tags_xml)
        self.assertTrue(mkv.is_conform(self.info, self.target, self.opts, tags))

    def test_tags_absents_signales(self):
        # Régression : un fichier vide de tags était declare conforme, et --skip-done le sautait.
        etat = self.resultat(set())
        self.assertFalse(etat["tags"][0])
        self.assertEqual(etat["tags"][1], "2 manquant(s), 0 en trop")

    def test_tags_perimes_signales(self):
        tags = {(50, "TITLE", "Iron Man"), (50, "GENRE", "Comedie")}
        self.assertEqual(self.resultat(tags)["tags"][1], "1 manquant(s), 1 en trop")

    def test_pas_de_controle_sans_relecture(self):
        self.assertNotIn("tags", self.resultat(None))
        self.assertTrue(mkv.is_conform(self.info, self.target, self.opts))


if __name__ == "__main__":
    unittest.main()
