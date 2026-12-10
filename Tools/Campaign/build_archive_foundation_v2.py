from ui_v2_common import *
for n,t,val in [('V2ScreenMode','int',0),('V2ResultSelection','int',0),('V2OldLayout','int',-1),('V2Page','int',0),('V2PageSize','int',6),('V2Count','int',0),('V2HistoryCount','int',0),('V2Selected','int',0),('V2RecordIndex','int',-1),('V2RevealStarted','float',0),('V2Help','bool','false'),('V2Reply','struct','')]:v(A,n,t,val,'/Script/UMG.EventReply' if t=='struct' else '')
for fn in ['RefreshV2Archive','ShowGallery','ShowDebrief','RefreshV2Telemetry','RequestArchiveNew','ContinueSelected','BackV2','RevealNext','AnimateRevealV2','RefreshFolderSelection','FocusResultV2','ActivateResultV2']:signature(A,fn)
for fn in ['SelectFolderIndex','OpenDossier']:signature(A,fn,[param('Index','int')])
signature(A,'ChangeArchivePage',[param('Delta','int')])
compile_save(A)
