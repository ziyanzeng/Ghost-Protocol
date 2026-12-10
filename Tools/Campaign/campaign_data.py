"""Campaign authoring data; runtime values are baked into editable Blueprints."""
MAPS=[
 dict(name='NewMap',title='STATION STREET',path='/Game/map/NewMap',texture='/Game/Alpha/UI/T_NewMapOverview',span=14000,center=(0,400,0)),
 dict(name='L2_Factory',title='PRODUCTION FACTORY',path='/Game/map/Levels/L2_Factory',texture='/Game/map/Levels/Minimap/T_L2_Factory_Overview',span=11000,center=(0,0,0)),
 dict(name='L3_SkyscraperStreet',title='SKYSCRAPER STREET',path='/Game/map/Levels/L3_SkyscraperStreet',texture='/Game/map/Levels/Minimap/T_L3_SkyscraperStreet_Overview',span=13000,center=(0,0,0)),
 dict(name='L4_Shipyard',title='SHIPYARD',path='/Game/map/Levels/L4_Shipyard',texture='/Game/map/Levels/Minimap/T_L4_Shipyard_Overview',span=15000,center=(0,0,0)),
 dict(name='L5_Field',title='FIELD',path='/Game/map/Levels/L5_Field',texture='/Game/map/Levels/Minimap/T_L5_Field_Overview',span=19000,center=(0,0,0)),
 dict(name='L6_MilitaryBase',title='MILITARY BASE',path='/Game/map/Levels/L6_MilitaryBase',texture='/Game/map/Levels/Minimap/T_L6_MilitaryBase_Overview',span=16000,center=(0,0,0)),
]
# Basic, Fast, Tank, Sniper. One atomic batch per round, two rounds per map.
ROSTERS=[(6,0,0,0),(10,0,0,0),(12,4,0,0),(14,6,2,0),(12,8,0,4),(10,10,2,6),(10,14,5,3),(8,16,8,4),(6,20,6,6),(4,22,6,8),(0,22,9,9),(0,18,10,12)]
LEVELS=['DamageLevel','HealthLevel','SpeedLevel','FireRateLevel','ReloadLevel','HealLevel','BounceLevel','PierceLevel','VitalityLevel']
WEAPONS=[('PST','BP_SKM_Pistol',1),('AR','BP_KA47_X',2),('SG','BP_Shotgun',3),('MG','BP_MachineGun',4)]
