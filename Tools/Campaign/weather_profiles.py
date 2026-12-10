"""Photographic sky and IBL share orientation; sun/moon follow their brightest bank.
Rain gain is 0.10, exactly half the previous 0.20 component multiplier.
"""
RAIN_VOLUME = 0.10
WEATHER = [
 dict(label='DAY / CLEAR',site='Harbor',sun=4.6,sky=1.65,pitch=-7.69,yaw=218,source_angle=1.4,sky_exposure=1.0,sky_tint=(1.,1.,1.),fog=.004,horizon=(.48,.58,.67),light=(1.,.88,.72),wetness=0.),
 dict(label='DAY / OVERCAST',site='City',sun=1.8,sky=2.65,pitch=-34.673,yaw=158,source_angle=10.,sky_exposure=1.15,sky_tint=(1.,1.,1.),fog=.009,horizon=(.42,.49,.55),light=(.95,.98,1.),wetness=.10),
 dict(label='DAY / RAIN',site='City',sun=1.45,sky=2.5,pitch=-34.673,yaw=158,source_angle=12.,sky_exposure=.95,sky_tint=(.92,.97,1.),fog=.014,horizon=(.35,.43,.51),light=(.88,.94,1.),wetness=1.),
 dict(label='NIGHT / CLEAR',site='Harbor',sun=.65,sky=1.05,pitch=-7.69,yaw=218,source_angle=1.0,sky_exposure=.10,sky_tint=(.42,.62,1.),fog=.004,horizon=(.07,.11,.18),light=(.62,.78,1.),wetness=0.),
 dict(label='NIGHT / OVERCAST',site='City',sun=.55,sky=1.55,pitch=-34.673,yaw=158,source_angle=8.,sky_exposure=.16,sky_tint=(.52,.68,1.),fog=.009,horizon=(.09,.14,.21),light=(.65,.80,1.),wetness=.10),
 dict(label='NIGHT / RAIN',site='City',sun=.48,sky=1.5,pitch=-34.673,yaw=158,source_angle=10.,sky_exposure=.13,sky_tint=(.50,.66,1.),fog=.013,horizon=(.08,.13,.20),light=(.62,.78,1.),wetness=1.),
]
