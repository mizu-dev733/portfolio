# 試作 50（「こっち側」の部屋を本物の素材＝Poly Haven に置き換えた画に差し替え）の確認。中身は tools/capture47.py と同じ（About・場面転換の動画・滴の拡大）で、保存先だけ shots/proto50
# python -X utf8 tools/capture50.py [sizes=pc1440,sp390] [parts=about,trip,drops]
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capture47.py'), encoding='utf-8').read().replace('proto47', 'proto50')
exec(compile(src, __file__, 'exec'), {'__file__': __file__, '__name__': '__main__'})
