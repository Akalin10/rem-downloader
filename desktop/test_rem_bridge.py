import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch
import rem_bridge

from rem_bridge import Bridge, identify_url, normalize_probe, no_cookie, local_cookie, Cancelled

class BridgeTests(unittest.TestCase):
    def test_platform_requires_domain_boundary(self):
        self.assertEqual(identify_url('文字 https://b23.tv/abcdef 复制')['platform'], 'bilibili')
        self.assertEqual(identify_url('https://youtube.com.example.org/watch?v=a')['platform'], 'other')
        self.assertIn('error', identify_url('file:///C:/Windows/win.ini'))
        self.assertIn('error', identify_url('https://user:password@example.org/'))

    def test_strict_formats_and_metadata(self):
        data = {'title':'Example','uploader':'Author','formats':[
            {'format_id':'video','height':1080,'vcodec':'avc','acodec':'none','filesize':400},
            {'format_id':'combined','height':720,'vcodec':'avc','acodec':'aac','filesize_approx':250},
            {'format_id':'audio','height':None,'vcodec':'none','acodec':'aac','filesize':100},
            {'format_id':'story','height':180,'vcodec':'none','ext':'mhtml'}]}
        self.assertEqual(normalize_probe(data, True)['heights'], [1080,720])
        self.assertEqual(normalize_probe(data, False)['heights'], [720])
        self.assertEqual(normalize_probe(data, True)['filesize'], 500)

    def test_cookie_removed_on_retry(self):
        cmd = ['yt-dlp','--cookies','private.txt','-f','best','--','https://example.org']
        retry = no_cookie(cmd)
        self.assertNotIn('private.txt', retry)
        self.assertEqual(retry[-3:], ['--no-cookies','--','https://example.org'])

    def test_cookie_source_is_not_changed(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture = Path(temp) / 'auth.txt'
            fixture.write_text('source')
            with local_cookie(['yt-dlp','--cookies',str(fixture),'--','https://example.org']) as cmd:
                copy = Path(cmd[2])
                self.assertNotEqual(copy, fixture)
                self.assertEqual(copy.read_text(), 'source')
                copy.write_text('modified')
            self.assertEqual(fixture.read_text(), 'source')
            self.assertFalse(copy.exists())

    def test_rejected_invalid_settings_and_format(self):
        with tempfile.TemporaryDirectory() as state:
            bridge = Bridge(state_dir=Path(state))
            self.assertIn('error', bridge.save_settings({'backend':'anything'}))
            self.assertIn('error', bridge.start_download('https://example.org/v', {'kind':'format','format_id':'--evil'}))
            self.assertIn('error', bridge.start_download('https://example.org/v', {'kind':'danmaku'}))

    def test_selection_and_ass_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bridge = Bridge(root / 'state')
            bridge._jobs['example'] = {}
            bridge._events['example'] = Event()
            class Client:
                def video(self, url):
                    return {'title':'Example', 'selected_page':1,
                            'pages':[{'page':1},{'page':2}]}
                def download(self, video, part, output, progress):
                    self.assert_part = part['page']
                    progress(1,1,0)
                    return [], Path(output) / 'ASS' / 'test.ass'
            client = Client()
            bridge._bili = lambda url, settings, action: action(client)
            options = {'part':2,'font_size':36,'opacity':85,'danmaku_duration':8}
            meta, saved = bridge._danmaku('example','https://b23.tv/abc',options,{'output':str(root)})
            self.assertEqual(client.assert_part, 2)
            self.assertEqual(Path(saved).suffix, '.ass')
            self.assertIn('[Events]', Path(saved).read_text(encoding='utf-8-sig'))
            self.assertEqual(meta['resolution'], 'ASS')
            bridge._events['example'].set()
            with self.assertRaises(Cancelled):
                bridge._danmaku('example','https://b23.tv/abc',options,{'output':str(root)})

    def test_cookie_status_depends_on_effective_site_routing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            original = root / 'original'
            legacy_cookies = original / 'Cookies'
            legacy_cookies.mkdir(parents=True)
            header = '# Netscape HTTP Cookie File\n'
            (legacy_cookies / 'twitter_cookies.txt').write_text(
                header + '#HttpOnly_.x.com\tTRUE\t/\tTRUE\t0\tfixture\tnever_return_me\n')
            (legacy_cookies / 'tiktok_cookies.txt').write_text(header + '\n# blank\n')
            (legacy_cookies / 'douyin_cookies.txt').write_text(
                header + '.other.example\tTRUE\t/\tTRUE\t0\tfixture\twrong_domain\n')
            with patch.object(rem_bridge, 'OLD', original):
                bridge = Bridge(root / 'state')
                rows = {v['platform']: v for v in bridge.cookie_status()}
                self.assertTrue(rows['x']['configured'])
                self.assertTrue(rows['x']['has_cookie'])
                self.assertNotIn('tiktok', rows)
                self.assertNotIn('douyin', rows)
                self.assertEqual(set(rows['x']), {'platform','label','configured','has_cookie','validation'})

    def test_download_no_longer_reads_or_records_gui_history(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / 'history.json'
            path.write_text('[{"existing":"unchanged"}]')
            bridge = Bridge(root)
            bridge._jobs['task'] = {'status':'running','progress':0}
            bridge._events['task'] = Event()
            bridge._danmaku = lambda *args: ({'title':'Fixture','resolution':'ASS'},str(root / 'output.ass'))
            bridge._work('task', {'url':'https://b23.tv/example','label':'Bilibili'}, {}, {}, 'danmaku', [])
            self.assertEqual(bridge.job('task')['status'], 'done')
            self.assertEqual(path.read_text(), '[{"existing":"unchanged"}]')
            self.assertFalse(hasattr(bridge,'history'))

    def test_random_background_is_gui_local_and_persisted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            original = root / 'original'
            original.mkdir()
            (original / 'download_settings.json').write_text('{"random_background":"on"}')
            with patch.object(rem_bridge, 'OLD', original):
                bridge = Bridge(root / 'state')
                self.assertEqual(bridge.settings()['random_background'], 'off')
                self.assertIn('error', bridge.save_settings({'random_background':'maybe'}))
                self.assertTrue(bridge.save_settings({'random_background':'on'})['ok'])
                self.assertEqual(Bridge(root / 'state').settings()['random_background'], 'on')

    def test_site_qualified_thumb_and_signatures(self):
        self.assertEqual(rem_bridge.bili_thumbnail_url('http://i1.hdslb.com/a.jpg'), 'https://i1.hdslb.com/a.jpg')
        self.assertEqual(rem_bridge.bili_thumbnail_url('//i0.hdslb.com/a.png'), 'https://i0.hdslb.com/a.png')
        for link in ('https://hdslb.com.example.com/a.jpg','https://secret@i1.hdslb.com/a.jpg',
                     'http://127.0.0.1/a.jpg','https://i1.hdslb.com:8080/a.jpg'):
            self.assertFalse(rem_bridge.bili_thumbnail_url(link))
        self.assertEqual(rem_bridge.image_content_type(b'\xff\xd8\xff' + b'X' * 12), 'image/jpeg')
        self.assertEqual(rem_bridge.image_content_type(b'<svg>'), '')

    def test_import_keeps_only_selected_sites_and_requires_login_markers(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            jar = root / 'complete.txt'
            header = '# Netscape HTTP Cookie File\n'
            jar.write_text(header + '.bilibili.com\tTRUE\t/\tTRUE\t0\tbuvid3\tfixture_buvid\n' +
                           '.youtube.com\tTRUE\t/\tTRUE\t0\tSAPISID\tfixture_youtube\n')
            bridge = Bridge(root / 'state')
            self.assertIn('error', bridge._import_cookie('bilibili',jar))
            jar.write_text(jar.read_text() + '.bilibili.com\tTRUE\t/\tTRUE\t0\tSESSDATA\topaque_fixture\n')
            with patch.object(rem_bridge,'verify_bili_session',return_value=True):
                accepted = bridge._import_cookie('bilibili',jar)
            self.assertTrue(accepted['ok'])
            self.assertEqual(accepted['sites'], ['哔哩哔哩'])
            self.assertNotIn('opaque_fixture',str(accepted))
            retained = bridge._managed_cookie('bilibili').read_text()
            self.assertIn('opaque_fixture',retained)
            self.assertNotIn('fixture_youtube',retained)
            self.assertIn('error',bridge._import_cookie('youtube',jar))
            jar.write_text(jar.read_text() + '.youtube.com\tTRUE\t/\tTRUE\t0\tLOGIN_INFO\tfixture_login\n')
            result = bridge._import_cookie('youtube',jar)
            self.assertTrue(result['ok'])
            self.assertNotIn('opaque_fixture',bridge._managed_cookie('youtube').read_text())

    def test_bilibili_live_rejection_preserves_previous_import_and_filters_listing(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            jar=root/'previous.txt'
            header='# Netscape HTTP Cookie File\n'
            jar.write_text(header + '.bilibili.com\tTRUE\t/\tTRUE\t0\tSESSDATA\tprevious_fixture\n')
            bridge=Bridge(root/'state')
            bridge.cookie_status=lambda: []
            with patch.object(rem_bridge,'verify_bili_session',return_value=True):
                self.assertTrue(bridge._import_cookie('bilibili',jar)['ok'])
            managed=bridge._managed_cookie('bilibili')
            jar.write_text(jar.read_text().replace('previous_fixture','rejected_fixture'))
            with patch.object(rem_bridge,'verify_bili_session',return_value=False):
                self.assertIn('error',bridge._import_cookie('bilibili',jar))
            self.assertIn('previous_fixture',managed.read_text())
            self.assertNotIn('rejected_fixture',managed.read_text())
            del bridge.cookie_status
            bridge._verified_bili.clear()
            with patch.object(rem_bridge,'verify_bili_session',return_value=False) as verify:
                self.assertFalse(any(r['platform']=='bilibili' for r in bridge.cookie_status()))
                self.assertFalse(any(r['platform']=='bilibili' for r in bridge.cookie_status()))
                verify.assert_called_once()

    def test_wallpaper_settings_persist_and_selection_is_atomic(self):
        import base64
        import struct
        import zlib
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            picture=root/'fixture.png'
            def png_chunk(kind,data):
                return struct.pack('>I',len(data)) + kind + data + struct.pack('>I',zlib.crc32(kind+data))
            sample=(b'\x89PNG\r\n\x1a\n' + png_chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0)) +
                    png_chunk(b'IDAT',zlib.compress(b'\0\0\0\0')) + png_chunk(b'IEND',b''))
            picture.write_bytes(sample)
            bridge=Bridge(root/'state')
            self.assertEqual(bridge.settings()['theme'],'light')
            self.assertEqual(bridge.settings()['wallpaper_brightness'],'100')
            self.assertFalse(bridge.wallpaper()['configured'])
            bridge._dialog=lambda kind: {'path':str(picture)}
            selected=bridge.pick_wallpaper()
            self.assertTrue(selected['ok'],selected)
            self.assertEqual(selected['settings']['wallpaper_enabled'],'on')
            self.assertTrue(selected['wallpaper']['data_url'].startswith('data:image/png;base64,'))
            self.assertNotIn(str(picture),str(selected))
            self.assertTrue(bridge.save_settings({'theme':'dark','wallpaper_brightness':42})['ok'])
            self.assertIn('error',bridge.save_settings({'wallpaper_brightness':101}))
            bridge=Bridge(root/'state')
            self.assertEqual(bridge.settings()['wallpaper_brightness'],'42')
            self.assertEqual(bridge.settings()['theme'],'dark')
            same=bridge.wallpaper()
            self.assertTrue(same['configured'])
            self.assertEqual(base64.b64decode(same['data_url'].split(',',1)[1]),sample)
            oversized=(b'\x89PNG\r\n\x1a\n' + png_chunk(b'IHDR',struct.pack('>IIBBBBB',99999,1,8,2,0,0,0)) +
                       png_chunk(b'IDAT',zlib.compress(b'\0\0\0\0')) + png_chunk(b'IEND',b''))
            with self.assertRaises(ValueError):
                rem_bridge.wallpaper_dimensions(oversized)
            broken=root/'broken.png'
            broken.write_bytes(b'<svg xmlns="http://www.w3.org/2000/svg"/>')
            bridge._dialog=lambda kind: {'path':str(broken)}
            self.assertIn('error',bridge.pick_wallpaper())
            self.assertEqual(bridge.wallpaper(),same)
            bridge._dialog=lambda kind: {'path':''}
            self.assertTrue(bridge.pick_wallpaper()['cancelled'])
            self.assertTrue(bridge.clear_wallpaper()['ok'])
            self.assertFalse(Bridge(root/'state').wallpaper()['configured'])

    def test_subtitle_language_selection_is_exact(self):
        with tempfile.TemporaryDirectory() as temp:
            bridge=Bridge(Path(temp))
            args=bridge._options('subtitles',{'subtitle_language':'en-US'},bridge.settings())
            self.assertEqual(args[args.index('--sub-langs')+1],r'^en\-US$')
            args=bridge._options('subtitles',{'subtitle_languages':['ja','zh-Hans']},bridge.settings())
            self.assertEqual(args[args.index('--sub-langs')+1],r'^ja$,^zh\-Hans$')
            args=bridge._options('subtitles',{'subtitle_language':'all'},bridge.settings())
            self.assertEqual(args[args.index('--sub-langs')+1],'all,-live_chat')
            with self.assertRaises(ValueError):
                bridge._options('subtitles',{'subtitle_language':'en.*'},bridge.settings())

if __name__ == '__main__':
    unittest.main()
