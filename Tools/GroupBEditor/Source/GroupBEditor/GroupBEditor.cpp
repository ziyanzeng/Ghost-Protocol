#include "GroupBEditor.h"
#include "Internationalization/StringTable.h"
#include "Internationalization/StringTableCore.h"
#include "AnimGraphNode_Base.h"
#include "AnimGraphNode_AssetPlayerBase.h"
#include "Animation/BlendSpace1D.h"
#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/SkeletalMeshSocket.h"
#include "K2Node_AddDelegate.h"
#include "K2Node_GetDataTableRow.h"
#include "K2Node_BreakStruct.h"
#include "ContentBrowserModule.h"
#include "IContentBrowserSingleton.h"

#include "GameFramework/PlayerInput.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "GameFramework/PlayerController.h"
#include "BehaviorTree/BehaviorTree.h"
#include "BehaviorTree/BTService.h"
#include "BehaviorTree/BlackboardData.h"
#include "BehaviorTree/Blackboard/BlackboardKeyType_Object.h"
#include "BehaviorTree/Blackboard/BlackboardKeyType_Vector.h"
#include "BehaviorTree/Blackboard/BlackboardKeyType_Bool.h"
#include "BehaviorTree/Composites/BTComposite_Selector.h"
#include "BehaviorTree/Composites/BTComposite_Sequence.h"
#include "BehaviorTree/Tasks/BTTask_MoveTo.h"
#include "BehaviorTree/Tasks/BTTask_Wait.h"
#include "BehaviorTree/Decorators/BTDecorator_Blackboard.h"
#include "BehaviorTreeGraph.h"
#include "BehaviorTreeEditor.h"
#include "BehaviorTreeGraphNode.h"
#include "EdGraphSchema_BehaviorTree.h"

#include "BlueprintEditor.h"
#include "EdGraphUtilities.h"
#include "LevelEditorViewport.h"
#include "Framework/Docking/TabManager.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/SWindow.h"
#include "NavMesh/NavMeshBoundsVolume.h"
#include "NavigationSystem.h"
#include "Builders/CubeBuilder.h"
#include "ActorFactories/ActorFactory.h"
#include "Modules/ModuleManager.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Editor.h"
#include "PlayInEditorDataTypes.h"
#include "Engine/Blueprint.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "Engine/SimpleConstructionScript.h"
#include "Engine/SCS_Node.h"
#include "Engine/UserDefinedEnum.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "Kismet2/EnumEditorUtils.h"
#include "KismetCompiler.h"
#include "K2Node_CallArrayFunction.h"
#include "EdGraphSchema_K2.h"
#include "K2Node_CallFunction.h"
#include "K2Node_CallParentFunction.h"
#include "K2Node_Event.h"
#include "K2Node_CustomEvent.h"
#include "K2Node_VariableGet.h"
#include "K2Node_VariableSet.h"
#include "K2Node_DynamicCast.h"
#include "K2Node_IfThenElse.h"
#include "K2Node_Self.h"
#include "K2Node_SwitchEnum.h"
#include "K2Node_ExecutionSequence.h"
#include "K2Node_ComponentBoundEvent.h"
#include "K2Node_AIMoveTo.h"
#include "K2Node_InputKey.h"
#include "K2Node_EnhancedInputAction.h"
#include "InputAction.h"
#include "K2Node_FunctionEntry.h"
#include "K2Node_MacroInstance.h"
#include "K2Node_SpawnActorFromClass.h"
#include "K2Node_CallDelegate.h"
#include "K2Node_CreateDelegate.h"
#include "K2Node_AddDelegate.h"
#include "K2Node_GetDataTableRow.h"
#include "K2Node_BreakStruct.h"
#include "K2Node_FunctionResult.h"
#include "EdGraphNode_Comment.h"
#include "WidgetBlueprint.h"
#include "Blueprint/WidgetBlueprintGeneratedClass.h"
#include "Blueprint/WidgetTree.h"
#include "Blueprint/UserWidget.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"
#include "Components/ProgressBar.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Subsystems/AssetEditorSubsystem.h"
#include "UObject/SavePackage.h"
#include "Misc/PackageName.h"
IMPLEMENT_MODULE(FDefaultModuleImpl, GroupBEditor)
using J = TSharedPtr<FJsonObject>;
static FString S(J O,const TCHAR* K,FString D=TEXT("")){ FString V;return O->TryGetStringField(K,V)?V:D; }
static double N(J O,const TCHAR* K,double D=0){double V;return O->TryGetNumberField(K,V)?V:D;}
static UClass* Cl(const FString& P){return LoadObject<UClass>(nullptr,*P);}
static FEdGraphPinType PT(J O){FEdGraphPinType T;auto C=S(O,TEXT("type"),TEXT("float"));if(C==TEXT("float")){T.PinCategory=UEdGraphSchema_K2::PC_Real;T.PinSubCategory=UEdGraphSchema_K2::PC_Double;}else T.PinCategory=FName(C);auto P=S(O,TEXT("subtype"));if(!P.IsEmpty())T.PinSubCategoryObject=LoadObject<UObject>(nullptr,*P);auto CT=S(O,TEXT("container"));if(CT==TEXT("array"))T.ContainerType=EPinContainerType::Array;else if(CT==TEXT("set"))T.ContainerType=EPinContainerType::Set;return T;}
static bool Prop(UObject* O,FString K,FString V){if(!O)return false;if(K==TEXT("StaticMesh")){if(auto Mesh=Cast<UStaticMeshComponent>(O))return Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*V));}FProperty* P=O->GetClass()->FindPropertyByName(FName(K));return P&&P->ImportText_Direct(*V,P->ContainerPtrToValuePtr<void>(O),O,PPF_None);}
static void Props(UObject* O,J Jj){for(auto& V:Jj->Values)Prop(O,FString(V.Key),V.Value->AsString());}
static FString Out(J O){FString R;FJsonSerializer::Serialize(O.ToSharedRef(),TJsonWriterFactory<>::Create(&R));return R;}
static UEdGraph* Graph(UBlueprint* B,FString Name){for(auto G:B->UbergraphPages)if(G->GetName()==Name)return G;for(auto G:B->FunctionGraphs)if(G->GetName()==Name)return G;for(auto G:B->DelegateSignatureGraphs)if(G->GetName()==Name)return G;TArray<UEdGraph*> All;B->GetAllGraphs(All);for(auto G:All)if(G->GetName()==Name)return G;return nullptr;}
static J Describe(UEdGraphNode* Node){J R=MakeShared<FJsonObject>();R->SetNumberField(TEXT("x"),Node->NodePosX);R->SetNumberField(TEXT("y"),Node->NodePosY);R->SetStringField(TEXT("title"),Node->GetNodeTitle(ENodeTitleType::FullTitle).ToString());TArray<TSharedPtr<FJsonValue>> A;for(auto P:Node->Pins){J V=MakeShared<FJsonObject>();V->SetStringField(TEXT("name"),P->PinName.ToString());V->SetStringField(TEXT("type"),P->PinType.PinCategory.ToString());V->SetStringField(TEXT("direction"),P->Direction==EGPD_Input?TEXT("in"):TEXT("out"));V->SetStringField(TEXT("default"),P->DefaultValue);V->SetNumberField(TEXT("links"),P->LinkedTo.Num());A.Add(MakeShared<FJsonValueObject>(V));}R->SetArrayField(TEXT("pins"),A);return R;}
FString UGroupBEditorLibrary::Run(const FString& Json){
 J O; if(!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),O))return TEXT("Invalid JSON");
 J R=MakeShared<FJsonObject>(); FString A=S(O,TEXT("action")),Path=S(O,TEXT("asset"));UBlueprint* B=LoadObject<UBlueprint>(nullptr,*Path);
 auto Fail=[&](FString M){R->SetStringField(TEXT("error"),M);return Out(R);};
 if(A==TEXT("inspect_widget")){
  auto Widget=FindObject<UWidget>(nullptr,*S(O,TEXT("object")));if(Widget){auto Geo=Widget->GetCachedGeometry();R->SetStringField(TEXT("size"),Geo.GetLocalSize().ToString());R->SetStringField(TEXT("position"),Geo.GetAbsolutePosition().ToString());R->SetStringField(TEXT("visibility"),Widget->GetVisibility()==ESlateVisibility::Visible?TEXT("Visible"):TEXT("Other"));}
  auto& Slate=FSlateApplication::Get();auto Cursor=Slate.GetCursorPos();R->SetStringField(TEXT("cursor"),Cursor.ToString());auto Hit=Slate.LocateWindowUnderMouse(Cursor,Slate.GetInteractiveTopLevelWindows());TArray<TSharedPtr<FJsonValue>> Trail;for(int32 I=0;I<Hit.Widgets.Num();I++){Trail.Add(MakeShared<FJsonValueString>(Hit.Widgets[I].Widget->GetTypeAsString()));}R->SetArrayField(TEXT("hit_path"),Trail);return Out(R);
 }else if(A==TEXT("play")){FRequestPlaySessionParams Params;GEditor->RequestPlaySession(Params);return TEXT("{}");}else if(A==TEXT("test_input")){
 auto W=GEditor->PlayWorld;auto PC=W?W->GetFirstPlayerController():nullptr;if(!PC)return Fail(TEXT("No PIE player controller"));
 FKey Key(FName(S(O,TEXT("key"))));bool Handled=false;
 auto Device=IPlatformInputDeviceMapper::Get().GetDefaultInputDevice();
 FInputKeyEventArgs Params(nullptr,Device,Key,S(O,TEXT("event"))==TEXT("release")?IE_Released:IE_Pressed,N(O,TEXT("value"),1),false,FPlatformTime::Cycles64());
 if(Key.IsAnalog())Params=FInputKeyEventArgs(nullptr,Device,Key,N(O,TEXT("value")),1.f/60.f,1,FPlatformTime::Cycles64());
 if(S(O,TEXT("event"))!=TEXT("query"))Handled=PC->InputKey(Params);
 R->SetBoolField(TEXT("handled"),Handled);R->SetBoolField(TEXT("down"),PC->IsInputKeyDown(Key));
 R->SetNumberField(TEXT("player_user"),PC->GetPlatformUserId().GetInternalId());R->SetNumberField(TEXT("device_user"),IPlatformInputDeviceMapper::Get().GetUserForInputDevice(Device).GetInternalId());
 R->SetStringField(TEXT("input_class"),GetNameSafe(PC->PlayerInput));
 return Out(R);
 }else if(A==TEXT("focus_bt")){auto T=LoadObject<UBehaviorTree>(nullptr,*Path);auto Sub=GEditor->GetEditorSubsystem<UAssetEditorSubsystem>();Sub->OpenEditorForAsset(T);if(auto Ed=Sub->FindEditorForAsset(T,false)){auto BT=static_cast<FBehaviorTreeEditor*>(Ed);if(auto GE=BT->GetFocusedGraphPtr().Pin()){GE->SetViewLocation(FVector2D(N(O,TEXT("x"),-2600),N(O,TEXT("y"),-100)),N(O,TEXT("zoom"),0.25));}}return TEXT("{}");}else if(A==TEXT("repair_bt")){auto T=LoadObject<UBehaviorTree>(nullptr,*Path);if(!T||!T->BTGraph)return Fail(TEXT("Tree graph missing"));ForEachObjectWithOuter(T->BTGraph,[](UObject* Obj){if(auto N=Cast<UAIGraphNode>(Obj))N->UpdateNodeClassData();},true);Cast<UBehaviorTreeGraph>(T->BTGraph)->UpdateAsset();T->MarkPackageDirty();return TEXT("{}");}else if(A==TEXT("behavior_tree")){
 FString BBPath=TEXT("/Game/GroupB/AI/BB_Enemy");auto BPkg=CreatePackage(*BBPath);
 auto BB=LoadObject<UBlackboardData>(nullptr,*BBPath);if(!BB){BB=NewObject<UBlackboardData>(BPkg,TEXT("BB_Enemy"),RF_Public|RF_Standalone);FAssetRegistryModule::AssetCreated(BB);}BB->Keys.Empty();
 auto Key=[&](FName Name,UClass* Type){FBlackboardEntry E;E.EntryName=Name;E.KeyType=NewObject<UBlackboardKeyType>(BB,Type);if(Type==UBlackboardKeyType_Object::StaticClass())Prop(E.KeyType,TEXT("BaseClass"),TEXT("/Script/Engine.Actor"));BB->Keys.Add(E);};
 Key(TEXT("TargetActor"),UBlackboardKeyType_Object::StaticClass());Key(TEXT("CanAttack"),UBlackboardKeyType_Bool::StaticClass());Key(TEXT("Inactive"),UBlackboardKeyType_Bool::StaticClass());BB->PostEditChange();BB->MarkPackageDirty();
 auto Pkg=CreatePackage(*Path);auto Tree=LoadObject<UBehaviorTree>(nullptr,*Path);if(!Tree){Tree=NewObject<UBehaviorTree>(Pkg,FName(FPackageName::GetLongPackageAssetName(Path)),RF_Public|RF_Standalone);FAssetRegistryModule::AssetCreated(Tree);}Tree->BlackboardAsset=BB;
 auto Root=NewObject<UBTComposite_Selector>(Tree);Root->NodeName=TEXT("Enemy priorities: inactive / attack / chase");Tree->RootNode=Root;Root->Services.Add(NewObject<UBTService>(Tree,Cl(S(O,TEXT("service")))));
 auto Gate=[&](UBTCompositeNode* Parent,UBTCompositeNode* Child,const TCHAR* KeyName){FBTCompositeChild Link;Link.ChildComposite=Child;auto D=NewObject<UBTDecorator_Blackboard>(Tree);Prop(D,TEXT("BlackboardKey"),FString::Printf(TEXT("(SelectedKeyName=\"%s\")"),KeyName));Prop(D,TEXT("OperationType"),TEXT("0"));Prop(D,TEXT("BasicOperation"),TEXT("Set"));Prop(D,TEXT("FlowAbortMode"),TEXT("Both"));static_cast<UBTNode*>(D)->InitializeFromAsset(*Tree);Link.Decorators.Add(D);Parent->Children.Add(Link);};
 auto Task=[&](UBTCompositeNode* Parent,UClass* Type){FBTCompositeChild Link;auto T=NewObject<UBTTaskNode>(Tree,Type);Link.ChildTask=T;Parent->Children.Add(Link);return T;};
 auto Move=[&](UBTCompositeNode* Parent,const TCHAR* KeyName,float Radius){auto T=Task(Parent,UBTTask_MoveTo::StaticClass());Prop(T,TEXT("BlackboardKey"),FString::Printf(TEXT("(SelectedKeyName=\"%s\")"),KeyName));Prop(T,TEXT("AcceptableRadius"),FString::Printf(TEXT("(DefaultValue=%f)"),Radius));Prop(T,TEXT("bAllowPartialPath"),TEXT("(DefaultValue=False)"));T->InitializeFromAsset(*Tree);};
 auto Idle=NewObject<UBTComposite_Sequence>(Tree);Idle->NodeName=TEXT("Respawn / player dead");Gate(Root,Idle,TEXT("Inactive"));auto Wait=Task(Idle,UBTTask_Wait::StaticClass());Prop(Wait,TEXT("WaitTime"),TEXT("(DefaultValue=0.5)"));
 auto Attack=NewObject<UBTComposite_Sequence>(Tree);Attack->NodeName=TEXT("Attack with range and visibility recheck");Gate(Root,Attack,TEXT("CanAttack"));Task(Attack,Cl(S(O,TEXT("attack"))));auto AW=Task(Attack,UBTTask_Wait::StaticClass());Prop(AW,TEXT("WaitTime"),TEXT("(DefaultValue=0.1)"));
 auto Chase=NewObject<UBTComposite_Sequence>(Tree);Chase->NodeName=TEXT("Pursue player on complete NavMesh path");Gate(Root,Chase,TEXT("TargetActor"));Move(Chase,TEXT("TargetActor"),85);auto CW=Task(Chase,UBTTask_Wait::StaticClass());Prop(CW,TEXT("WaitTime"),TEXT("(DefaultValue=0.1)"));
 auto G=Cast<UBehaviorTreeGraph>(FBlueprintEditorUtils::CreateNewGraph(Tree,TEXT("Behavior Tree"),UBehaviorTreeGraph::StaticClass(),UEdGraphSchema_BehaviorTree::StaticClass()));Tree->BTGraph=G;G->GetSchema()->CreateDefaultNodesForGraph(*G);G->OnCreated();
 TMap<UObject*,FIntPoint> Pos;Pos.Add(Root,FIntPoint(0,180));for(int I=0;I<Root->Children.Num();I++){auto Branch=Root->Children[I].ChildComposite;int X=(I*1400)-2100;Pos.Add(Branch,FIntPoint(X,500));for(int K=0;K<Branch->Children.Num();K++)Pos.Add(Branch->Children[K].ChildTask,FIntPoint(X+(K-1)*360,950));}
 for(auto Node:G->Nodes)if(auto BN=Cast<UBehaviorTreeGraphNode>(Node)){if(auto XY=Pos.Find(BN->NodeInstance)){BN->NodePosX=XY->X;BN->NodePosY=XY->Y;}}
 TArray<UObject*> GraphObjects;GetObjectsWithOuter(G,GraphObjects,EGetObjectsFlags::IncludeNestedObjects);for(auto Obj:GraphObjects){if(auto Node=Cast<UAIGraphNode>(Obj)){if(Node->NodeInstance){Node->NodeInstance->ClearFlags(RF_Transient);Node->NodeInstance->SetFlags(RF_Transactional);if(Node->NodeInstance->GetOuter()!=Tree)Node->NodeInstance->Rename(nullptr,Tree,REN_DontCreateRedirectors|REN_NonTransactional);}Node->UpdateNodeClassData();}}
 G->UpdateAsset();Tree->MarkPackageDirty();return TEXT("{}");
 }else if(A==TEXT("robot_sockets")){
 auto Mesh=LoadObject<USkeletalMesh>(nullptr,*Path);if(!Mesh)return Fail(TEXT("Mesh missing"));
 Mesh->GetMeshOnlySocketList().RemoveAll([](const USkeletalMeshSocket* Socket){return !Socket||Socket->SocketName.IsNone();});
 for(auto Value:O->GetArrayField(TEXT("sockets"))){auto Spec=Value->AsObject();auto Name=FName(S(Spec,TEXT("name")));auto Socket=Mesh->FindSocket(Name);
 if(!Socket){Socket=NewObject<USkeletalMeshSocket>(Mesh);Socket->SocketName=Name;Mesh->AddSocket(Socket);}Socket->BoneName=FName(S(Spec,TEXT("bone")));if(Spec->HasField(TEXT("props")))Props(Socket,Spec->GetObjectField(TEXT("props")));}
 Mesh->RebuildSocketMap();Mesh->MarkPackageDirty();return TEXT("{}");
 }else if(A==TEXT("blendspace")){
 auto Pkg=CreatePackage(*Path);auto Blend=LoadObject<UBlendSpace1D>(nullptr,*Path);
 if(!Blend){Blend=NewObject<UBlendSpace1D>(Pkg,FName(FPackageName::GetLongPackageAssetName(Path)),RF_Public|RF_Standalone);FAssetRegistryModule::AssetCreated(Blend);}
 Blend->SetSkeleton(LoadObject<USkeleton>(nullptr,*S(O,TEXT("skeleton"))));
 // Use reflected properties for the editor-only axis settings, then public sample APIs.
 if(!Prop(Blend,TEXT("BlendParameters"),TEXT("(DisplayName=Speed,Min=0.0,Max=450.0,GridNum=6)")))return Fail(TEXT("Cannot configure blend axis"));
 for(int32 I=Blend->GetNumberOfBlendSamples()-1;I>=0;--I)Blend->DeleteSample(I);
 for(auto V:O->GetArrayField(TEXT("samples"))){auto Q=V->AsObject();auto Anim=LoadObject<UAnimSequence>(nullptr,*S(Q,TEXT("animation")));if(!Anim)return Fail(TEXT("Blend sample missing"));Blend->AddSample(Anim,FVector(N(Q,TEXT("speed")),0,0));}
 Blend->ValidateSampleData();Blend->ResampleData();Blend->PostEditChange();Blend->MarkPackageDirty();return TEXT("{}");
 }else if(A==TEXT("view")){
 for(auto C:GEditor->GetLevelViewportClients())if(C&&C->IsPerspective()){C->SetViewLocation(FVector(N(O,TEXT("x"),-2500),N(O,TEXT("y"),-5400),N(O,TEXT("z"),3900)));C->SetViewRotation(FRotator(N(O,TEXT("pitch"),-34),N(O,TEXT("yaw"),48),0));C->SetRealtime(true);C->EngineShowFlags.SetNavigation(O->HasField(TEXT("nav"))&&O->GetBoolField(TEXT("nav")));C->Invalidate(true,true);}GEditor->RedrawLevelEditingViewports(true);if(auto W=FGlobalTabmanager::Get()->GetRootWindow())W->BringToFront(true);return TEXT("{}");
 }else if(A==TEXT("nav")){
 auto W=GEditor->GetEditorWorldContext().World();auto V=W->SpawnActor<ANavMeshBoundsVolume>(FVector(N(O,TEXT("x")),N(O,TEXT("y")),N(O,TEXT("z"))),FRotator::ZeroRotator);
 auto Builder=NewObject<UCubeBuilder>();Builder->X=N(O,TEXT("width"),6000);Builder->Y=N(O,TEXT("depth"),3500);Builder->Z=N(O,TEXT("height"),1600);UActorFactory::CreateBrushForVolumeActor(V,Builder);V->SetActorLabel(TEXT("GroupB_NavMeshBounds"));V->PostEditChange();if(auto Nav=FNavigationSystem::GetCurrent<UNavigationSystemV1>(W)){Nav->OnNavigationBoundsUpdated(V);Nav->Build();}return TEXT("{}");
 }else if(A==TEXT("windows")){
 TFunction<void(TSharedRef<SWindow>)> Resize=[&](TSharedRef<SWindow> W){if(W->GetType()==EWindowType::Normal)W->ReshapeWindow(FVector2D(20,40),FVector2D(N(O,TEXT("width"),1800),N(O,TEXT("height"),1000)));for(auto C:W->GetChildWindows())Resize(C);};for(auto W:FSlateApplication::Get().GetTopLevelWindows())Resize(W);return TEXT("{}");
 }else if(A==TEXT("create")){
  if(!B){auto P=CreatePackage(*Path);auto Parent=Cl(S(O,TEXT("parent")));if(!Parent)return Fail(TEXT("Parent missing"));bool W=Parent->IsChildOf(UUserWidget::StaticClass());B=FKismetEditorUtilities::CreateBlueprint(Parent,P,FName(FPackageName::GetLongPackageAssetName(Path)),Parent==UInterface::StaticClass()?BPTYPE_Interface:BPTYPE_Normal,W?UWidgetBlueprint::StaticClass():UBlueprint::StaticClass(),W?UWidgetBlueprintGeneratedClass::StaticClass():UBlueprintGeneratedClass::StaticClass());FAssetRegistryModule::AssetCreated(B);}
 }else if(A==TEXT("enum")){
  auto E=LoadObject<UUserDefinedEnum>(nullptr,*Path);if(!E){auto P=CreatePackage(*Path);E=Cast<UUserDefinedEnum>(FEnumEditorUtils::CreateUserDefinedEnum(P,FName(FPackageName::GetLongPackageAssetName(Path)),RF_Public|RF_Standalone));FAssetRegistryModule::AssetCreated(E);auto Names=O->GetArrayField(TEXT("names"));for(int32 I=0;I<Names.Num();I++){FEnumEditorUtils::AddNewEnumeratorForUserDefinedEnum(E);FEnumEditorUtils::SetEnumeratorDisplayName(E,I,FText::FromString(Names[I]->AsString()));}E->MarkPackageDirty();}R->SetStringField(TEXT("path"),E->GetPathName());return Out(R);
 }else if(A==TEXT("append_enum_entries")){
  auto Enum=LoadObject<UUserDefinedEnum>(nullptr,*Path);
  if(!Enum)return Fail(TEXT("Enum missing: ")+Path);
  const auto& Expected=O->GetArrayField(TEXT("expected"));
  if(Enum->NumEnums()!=Expected.Num()+1)return Fail(TEXT("Unexpected enum length: ")+Path);
  for(int32 Index=0;Index<Expected.Num();++Index){
   if(Enum->GetDisplayNameTextByIndex(Index).ToString()!=Expected[Index]->AsString())
    return Fail(TEXT("Unexpected enum entry: ")+Path);
  }
  Enum->Modify();
  TArray<TSharedPtr<FJsonValue>> Entries;
  for(const auto& Name:O->GetArrayField(TEXT("names"))){
   const int32 Index=Enum->NumEnums()-1;
   FEnumEditorUtils::AddNewEnumeratorForUserDefinedEnum(Enum);
   FEnumEditorUtils::SetEnumeratorDisplayName(Enum,Index,FText::FromString(Name->AsString()));
   Entries.Add(MakeShared<FJsonValueString>(Enum->GetNameStringByIndex(Index)));
  }
  Enum->MarkPackageDirty();
  R->SetArrayField(TEXT("entries"),Entries);
  return Out(R);
 }else if(A==TEXT("string_table")){
  auto Table=LoadObject<UStringTable>(nullptr,*Path);
  if(!Table){Table=NewObject<UStringTable>(CreatePackage(*Path),FName(FPackageName::GetLongPackageAssetName(Path)),RF_Public|RF_Standalone);FAssetRegistryModule::AssetCreated(Table);}
  auto Data=Table->GetMutableStringTable();Data->SetNamespace(S(O,TEXT("namespace"),TEXT("GhostShop")));
  for(auto Value:O->GetArrayField(TEXT("entries"))){auto Spec=Value->AsObject();Data->SetSourceString(S(Spec,TEXT("key")),S(Spec,TEXT("text")),S(Spec,TEXT("context")));}
  Table->MarkPackageDirty();return Out(R);
 }else if(!B)return Fail(TEXT("Blueprint missing: ")+Path);
 if(A==TEXT("var")){if(B->NewVariables.ContainsByPredicate([&](const FBPVariableDescription& V){return V.VarName==FName(S(O,TEXT("name")));}))return TEXT("{}");auto T=PT(O);auto Name=FName(S(O,TEXT("name")));if(!FBlueprintEditorUtils::AddMemberVariable(B,Name,T,S(O,TEXT("default"))))return Fail(TEXT("Cannot add variable"));FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(B,Name,false);FBlueprintEditorUtils::SetBlueprintVariableCategory(B,Name,nullptr,FText::FromString(S(O,TEXT("category"),TEXT("GroupB"))));
 }else if(A==TEXT("component")){
  auto C=Cl(S(O,TEXT("class")));if(!C)return Fail(TEXT("Component class missing"));auto Existing=B->SimpleConstructionScript->FindSCSNode(FName(S(O,TEXT("name"))));if(Existing)return TEXT("{}");auto Node=B->SimpleConstructionScript->CreateNode(C,FName(S(O,TEXT("name"))));auto Parent=B->SimpleConstructionScript->FindSCSNode(FName(S(O,TEXT("parent"))));if(Parent)Parent->AddChildNode(Node);else B->SimpleConstructionScript->AddNode(Node);if(O->HasField(TEXT("props")))Props(Node->ComponentTemplate,O->GetObjectField(TEXT("props")));R->SetStringField(TEXT("component"),Node->ComponentTemplate->GetPathName());
 }else if(A==TEXT("implement_interface")){
  auto Interface=Cl(S(O,TEXT("interface")));if(!Interface)return Fail(TEXT("Interface missing"));if(!B->GeneratedClass->ImplementsInterface(Interface))FBlueprintEditorUtils::ImplementNewInterface(B,FTopLevelAssetPath(Interface));
 }else if(A==TEXT("defaults")){
  UObject* Target=B->GeneratedClass?B->GeneratedClass->GetDefaultObject():nullptr;auto Comp=S(O,TEXT("component"));if(!Comp.IsEmpty()&&Target){auto P=FindFProperty<FObjectProperty>(Target->GetClass(),FName(Comp));if(P&&P->GetObjectPropertyValue_InContainer(Target))Target=P->GetObjectPropertyValue_InContainer(Target);else{auto Node=B->SimpleConstructionScript->FindSCSNode(FName(Comp));Target=Node?Node->ComponentTemplate:nullptr;}}
  if(!Target)return Fail(TEXT("Default target missing"));for(auto& KV:O->GetObjectField(TEXT("props"))->Values)if(!Prop(Target,FString(KV.Key),KV.Value->AsString()))return Fail(FString(TEXT("Property missing/invalid: "))+FString(KV.Key));Target->PostEditChange();
 }else if(A==TEXT("widget")){
  auto W=Cast<UWidgetBlueprint>(B);if(!W)return Fail(TEXT("Not Widget BP"));if(!W->WidgetTree)W->WidgetTree=NewObject<UWidgetTree>(W,TEXT("WidgetTree"),RF_Transactional);auto Tree=W->WidgetTree;
  auto Root=Cast<UCanvasPanel>(Tree->RootWidget);if(!Root){Root=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("RootCanvas"));Tree->RootWidget=Root;}
  for(auto V:O->GetArrayField(TEXT("widgets"))){auto Jj=V->AsObject();auto Name=FName(S(Jj,TEXT("name")));UWidget* X=Tree->FindWidget(Name);if(!X)X=Tree->ConstructWidget<UWidget>(Cl(S(Jj,TEXT("class"))),Name);X->bIsVariable=true;if(!W->WidgetVariableNameToGuidMap.Contains(Name))W->OnVariableAdded(Name);UPanelWidget* Parent=Root;if(Jj->HasField(TEXT("parent"))){Parent=Cast<UPanelWidget>(Tree->FindWidget(FName(S(Jj,TEXT("parent")))));if(!Parent)return Fail(TEXT("Widget parent missing"));}auto BaseSlot=Parent->AddChild(X);if(auto Slot=Cast<UCanvasPanelSlot>(BaseSlot)){Slot->SetPosition(FVector2D(N(Jj,TEXT("x")),N(Jj,TEXT("y"))));Slot->SetSize(FVector2D(N(Jj,TEXT("w"),300),N(Jj,TEXT("h"),40)));}if(Jj->HasField(TEXT("slot_props")))Props(BaseSlot,Jj->GetObjectField(TEXT("slot_props")));if(Jj->HasField(TEXT("props")))Props(X,Jj->GetObjectField(TEXT("props")));if(auto T=Cast<UTextBlock>(X)){T->SetText(FText::FromString(S(Jj,TEXT("text"))));auto Font=T->GetFont();Font.Size=N(Jj,TEXT("font"),22);T->SetFont(Font);}if(auto P=Cast<UProgressBar>(X)){P->SetPercent(1);P->SetFillColorAndOpacity(FLinearColor(.05,.8,.25));}}
  }else if(A==TEXT("override")){
  const FName Name(S(O,TEXT("name")));if(!Graph(B,Name.ToString())){
   auto Fn=B->ParentClass?B->ParentClass->FindFunctionByName(Name):nullptr;
   if(!Fn||!Fn->HasAnyFunctionFlags(FUNC_BlueprintEvent))return Fail(TEXT("Native Blueprint event missing: ")+Name.ToString());
   auto G=FBlueprintEditorUtils::CreateNewGraph(B,Name,UEdGraph::StaticClass(),UEdGraphSchema_K2::StaticClass());
   FBlueprintEditorUtils::AddFunctionGraph(B,G,false,Fn->GetOuterUClass());
   for(auto X:G->Nodes){if(Cast<UK2Node_FunctionEntry>(X))X->NodeComment=TEXT("entry");if(Cast<UK2Node_FunctionResult>(X))X->NodeComment=TEXT("result");}
  }
 }else if(A==TEXT("function")||A==TEXT("delegate")){
  FName Name(S(O,TEXT("name")));auto G=Graph(B,Name.ToString());
  if(!G){G=FBlueprintEditorUtils::CreateNewGraph(B,Name,UEdGraph::StaticClass(),UEdGraphSchema_K2::StaticClass());
   if(A==TEXT("delegate")){FEdGraphPinType T;T.PinCategory=UEdGraphSchema_K2::PC_MCDelegate;FBlueprintEditorUtils::AddMemberVariable(B,Name,T);G->bEditable=false;auto Schema=GetDefault<UEdGraphSchema_K2>();Schema->CreateDefaultNodesForGraph(*G);Schema->CreateFunctionGraphTerminators(*G,static_cast<UClass*>(nullptr));Schema->AddExtraFunctionFlags(G,FUNC_BlueprintCallable|FUNC_BlueprintEvent|FUNC_Public);Schema->MarkFunctionEntryAsEditable(G,true);B->DelegateSignatureGraphs.Add(G);}
   else FBlueprintEditorUtils::AddFunctionGraph(B,G,true,static_cast<UFunction*>(nullptr));
   UK2Node_FunctionEntry* Entry=nullptr;for(auto X:G->Nodes)if(auto E=Cast<UK2Node_FunctionEntry>(X)){Entry=E;E->NodeComment=TEXT("entry");}
   if(Entry&&O->HasField(TEXT("inputs")))for(auto I:O->GetArrayField(TEXT("inputs"))){auto Q=I->AsObject();Entry->CreateUserDefinedPin(FName(S(Q,TEXT("name"))),PT(Q),EGPD_Output);}
   if(O->HasField(TEXT("outputs"))){auto Ret=NewObject<UK2Node_FunctionResult>(G);Ret->FunctionReference=Entry->FunctionReference;Ret->CreateNewGuid();Ret->NodeComment=TEXT("result");Ret->NodePosX=1200;G->AddNode(Ret);Ret->AllocateDefaultPins();for(auto I:O->GetArrayField(TEXT("outputs"))){auto Q=I->AsObject();Ret->CreateUserDefinedPin(FName(S(Q,TEXT("name"))),PT(Q),EGPD_Input);}}
  }
 }else if(A==TEXT("graph")){
  auto G=Graph(B,S(O,TEXT("graph"),TEXT("EventGraph")));if(!G)return Fail(TEXT("Graph missing"));if(O->HasField(TEXT("clear"))&&O->GetBoolField(TEXT("clear"))){auto Old=G->Nodes;for(auto X:Old)if(!Cast<UK2Node_FunctionEntry>(X)&&!Cast<UK2Node_FunctionResult>(X))G->RemoveNode(X);}
  if(O->HasField(TEXT("remove_guids"))){auto Old=G->Nodes;for(auto X:Old)for(auto Id:O->GetArrayField(TEXT("remove_guids")))if(X->NodeGuid.ToString()==Id->AsString()){X->BreakAllNodeLinks();G->RemoveNode(X);break;}}
  TMap<FString,UEdGraphNode*> Nodes;for(auto X:G->Nodes){Nodes.Add(X->NodeComment,X);Nodes.Add(X->NodeGuid.ToString(),X);}
  TArray<TSharedPtr<FJsonValue>> Descs;
  for(auto V:O->GetArrayField(TEXT("nodes"))){auto Q=V->AsObject();auto K=S(Q,TEXT("kind"));UEdGraphNode* X=nullptr;
   if(K==TEXT("call")||K==TEXT("parent")){auto FClass=Cl(S(Q,TEXT("class")));if(!FClass)FClass=B->SkeletonGeneratedClass;auto Fn=FClass?FClass->FindFunctionByName(FName(S(Q,TEXT("function")))):nullptr;if(!Fn)return Fail(TEXT("Function missing: ")+S(Q,TEXT("function")));UK2Node_CallFunction* C=K==TEXT("parent")?static_cast<UK2Node_CallFunction*>(NewObject<UK2Node_CallParentFunction>(G)):(Fn->HasMetaData(TEXT("ArrayParm"))?static_cast<UK2Node_CallFunction*>(NewObject<UK2Node_CallArrayFunction>(G)):NewObject<UK2Node_CallFunction>(G));C->SetFromFunction(Fn);X=C;
   }else if(K==TEXT("return")){
    // Add a distinct return path when adapting a teammate function in place.
    // This avoids evaluating the original path's pure inputs on an Alpha path.
    UK2Node_FunctionEntry* Entry=nullptr;
    for(auto Node:G->Nodes)if(auto Candidate=Cast<UK2Node_FunctionEntry>(Node)){Entry=Candidate;break;}
    if(!Entry)return Fail(TEXT("Return node requires a function graph"));
    auto C=NewObject<UK2Node_FunctionResult>(G);C->FunctionReference=Entry->FunctionReference;X=C;
   }else if(K==TEXT("anim")){
    auto Type=Cl(S(Q,TEXT("class")));if(!Type||!Type->IsChildOf(UAnimGraphNode_Base::StaticClass()))return Fail(TEXT("Invalid animation node class"));
    auto C=NewObject<UAnimGraphNode_Base>(G,Type);if(Q->HasField(TEXT("props")))Props(C,Q->GetObjectField(TEXT("props")));
    if(auto Player=Cast<UAnimGraphNode_AssetPlayerBase>(C))if(Q->HasField(TEXT("asset")))Player->SetAnimationAsset(LoadObject<UAnimationAsset>(nullptr,*S(Q,TEXT("asset"))));X=C;
   }else if(K==TEXT("macro")){auto C=NewObject<UK2Node_MacroInstance>(G);auto MB=LoadObject<UBlueprint>(nullptr,*S(Q,TEXT("asset"),TEXT("/Engine/EditorBlueprintResources/StandardMacros.StandardMacros")));UEdGraph* MG=nullptr;if(MB)for(auto M:MB->MacroGraphs)if(M->GetName()==S(Q,TEXT("name")))MG=M;if(!MG)return Fail(TEXT("Macro missing: ")+S(Q,TEXT("name")));C->SetMacroGraph(MG);X=C;
   }else if(K==TEXT("row")){X=NewObject<UK2Node_GetDataTableRow>(G);
   }else if(K==TEXT("break_struct")){auto C=NewObject<UK2Node_BreakStruct>(G);C->StructType=LoadObject<UScriptStruct>(nullptr,*S(Q,TEXT("struct")));if(!C->StructType)return Fail(TEXT("Struct missing"));X=C;
   }else if(K==TEXT("drag")){auto Type=Cl(TEXT("/Script/UMGEditor.K2Node_CreateDragDropOperation"));if(!Type)return Fail(TEXT("UMG drag operation node unavailable"));X=NewObject<UEdGraphNode>(G,Type);
   }else if(K==TEXT("spawn")){X=NewObject<UK2Node_SpawnActorFromClass>(G);
   }else if(K==TEXT("add_delegate")){auto C=NewObject<UK2Node_AddDelegate>(G);auto Owner=Cl(S(Q,TEXT("class")));if(!Owner)Owner=B->SkeletonGeneratedClass;auto P=FindFProperty<FMulticastDelegateProperty>(Owner,FName(S(Q,TEXT("name"))));if(!P)return Fail(TEXT("Dispatcher missing"));C->SetFromProperty(P,Owner==B->SkeletonGeneratedClass,Owner);X=C;
   }else if(K==TEXT("delegate")){auto C=NewObject<UK2Node_CallDelegate>(G);auto Owner=Cl(S(Q,TEXT("class")));if(!Owner)Owner=B->SkeletonGeneratedClass;auto P=FindFProperty<FMulticastDelegateProperty>(Owner,FName(S(Q,TEXT("name"))));if(!P)return Fail(TEXT("Dispatcher missing"));C->SetFromProperty(P,Owner==B->SkeletonGeneratedClass,Owner);X=C;
   }else if(K==TEXT("event")){auto C=NewObject<UK2Node_Event>(G);auto Owner=Cl(S(Q,TEXT("class"),TEXT("/Script/Engine.Actor")));C->EventReference.SetExternalMember(FName(S(Q,TEXT("name"))),Owner);C->bOverrideFunction=true;X=C;
   }else if(K==TEXT("custom")){auto C=NewObject<UK2Node_CustomEvent>(G);C->CustomFunctionName=FName(S(Q,TEXT("name")));X=C;
   }else if(K==TEXT("get")||K==TEXT("set")){UK2Node_Variable* C=K==TEXT("get")?static_cast<UK2Node_Variable*>(NewObject<UK2Node_VariableGet>(G)):static_cast<UK2Node_Variable*>(NewObject<UK2Node_VariableSet>(G));auto Owner=Cl(S(Q,TEXT("class")));if(Owner)C->VariableReference.SetExternalMember(FName(S(Q,TEXT("name"))),Owner);else C->VariableReference.SetSelfMember(FName(S(Q,TEXT("name"))));X=C;
   }else if(K==TEXT("cast")){auto C=NewObject<UK2Node_DynamicCast>(G);C->TargetType=Cl(S(Q,TEXT("class")));C->SetPurity(false);X=C;
   }else if(K==TEXT("branch"))X=NewObject<UK2Node_IfThenElse>(G);
   else if(K==TEXT("self"))X=NewObject<UK2Node_Self>(G);
   else if(K==TEXT("sequence"))X=NewObject<UK2Node_ExecutionSequence>(G);
   else if(K==TEXT("move"))X=NewObject<UK2Node_AIMoveTo>(G);
   else if(K==TEXT("switch")){auto C=NewObject<UK2Node_SwitchEnum>(G);C->SetEnum(LoadObject<UEnum>(nullptr,*S(Q,TEXT("enum"))));X=C;
   }else if(K==TEXT("key")){auto C=NewObject<UK2Node_InputKey>(G);C->InputKey=FKey(FName(S(Q,TEXT("key"))));C->bExecuteWhenPaused=Q->HasField(TEXT("paused"))&&Q->GetBoolField(TEXT("paused"));X=C;
   }else if(K==TEXT("input_action")){auto C=NewObject<UK2Node_EnhancedInputAction>(G);C->InputAction=LoadObject<UInputAction>(nullptr,*S(Q,TEXT("asset")));if(!C->InputAction)return Fail(TEXT("Input action missing"));X=C;
   }else if(K==TEXT("bound")){auto C=NewObject<UK2Node_ComponentBoundEvent>(G);auto CP=FindFProperty<FObjectProperty>(B->SkeletonGeneratedClass,FName(S(Q,TEXT("component"))));if(!CP)return Fail(TEXT("Component property missing"));auto DP=FindFProperty<FMulticastDelegateProperty>(CP->PropertyClass,FName(S(Q,TEXT("delegate"))));if(!DP)return Fail(TEXT("Delegate missing"));C->InitializeComponentBoundEventParams(CP,DP);X=C;
   }else if(K==TEXT("comment")){auto C=NewObject<UEdGraphNode_Comment>(G);C->NodeWidth=N(Q,TEXT("w"),1200);C->NodeHeight=N(Q,TEXT("h"),400);C->NodeComment=S(Q,TEXT("text"));X=C;
   }else return Fail(TEXT("Unknown node kind: ")+K);
   X->CreateNewGuid();X->NodePosX=N(Q,TEXT("x"));X->NodePosY=N(Q,TEXT("y"));G->AddNode(X,false,false);X->AllocateDefaultPins();X->PostPlacedNewNode();X->NodeComment=K==TEXT("comment")?S(Q,TEXT("text")):S(Q,TEXT("id"));
   if(K==TEXT("return")&&Q->HasField(TEXT("outputs"))){
    auto Result=CastChecked<UK2Node_FunctionResult>(X);
    for(auto Output:Q->GetArrayField(TEXT("outputs"))){auto Spec=Output->AsObject();
     if(!Result->FindPin(FName(S(Spec,TEXT("name")))))Result->CreateUserDefinedPin(FName(S(Spec,TEXT("name"))),PT(Spec),EGPD_Input);
    }
   }
   if(K==TEXT("anim")&&Q->HasField(TEXT("expose"))){auto C=CastChecked<UAnimGraphNode_Base>(X);for(auto PinValue:Q->GetArrayField(TEXT("expose")))for(int32 I=0;I<C->ShowPinForProperties.Num();I++)if(C->ShowPinForProperties[I].PropertyName.ToString()==PinValue->AsString())C->SetPinVisibility(true,I);C->ReconstructNode();}
   if(K==TEXT("custom")&&Q->HasField(TEXT("inputs"))){for(auto I:Q->GetArrayField(TEXT("inputs"))){auto Ii=I->AsObject();CastChecked<UK2Node_CustomEvent>(X)->CreateUserDefinedPin(FName(S(Ii,TEXT("name"))),PT(Ii),EGPD_Output);}}
   Nodes.Add(S(Q,TEXT("id")),X);auto D=Describe(X);D->SetStringField(TEXT("id"),S(Q,TEXT("id")));Descs.Add(MakeShared<FJsonValueObject>(D));
  }
  auto Schema=G->GetSchema();TArray<TSharedPtr<FJsonValue>> Errors;
  // Class/object defaults first so dependent node pins reconstruct before connections.
  for(auto V:O->GetArrayField(TEXT("nodes"))){auto Q=V->AsObject();auto X=Nodes[S(Q,TEXT("id"))];if(Q->HasField(TEXT("defaults")))for(auto& KV:Q->GetObjectField(TEXT("defaults"))->Values){auto P=X->FindPin(FName(KV.Key));if(!P){Errors.Add(MakeShared<FJsonValueString>(S(Q,TEXT("id"))+TEXT(" missing pin ")+KV.Key));continue;}auto Val=KV.Value->AsString();if(P->PinType.PinCategory==UEdGraphSchema_K2::PC_Object||P->PinType.PinCategory==UEdGraphSchema_K2::PC_Class)Schema->TrySetDefaultObject(*P,LoadObject<UObject>(nullptr,*Val));else Schema->TrySetDefaultValue(*P,Val);}}
  if(O->HasField(TEXT("links")))for(auto V:O->GetArrayField(TEXT("links"))){auto L=V->AsArray();auto From=Nodes.Find(L[0]->AsString());auto To=Nodes.Find(L[2]->AsString());auto P=From?(*From)->FindPin(FName(L[1]->AsString()),EGPD_Output):nullptr;if(!P&&From&&L[1]->AsString()==TEXT("$cast"))if(auto DC=Cast<UK2Node_DynamicCast>(*From))P=DC->GetCastResultPin();auto Q=To?(*To)->FindPin(FName(L[3]->AsString()),EGPD_Input):nullptr;if(!P||!Q||!Schema->TryCreateConnection(P,Q))Errors.Add(MakeShared<FJsonValueString>(FString::Join(TArray<FString>{L[0]->AsString(),L[1]->AsString(),L[2]->AsString(),L[3]->AsString()},TEXT(" -> "))));}
  Descs.Empty();for(auto& Pair:Nodes){auto D=Describe(Pair.Value);D->SetStringField(TEXT("id"),Pair.Key);Descs.Add(MakeShared<FJsonValueObject>(D));}R->SetArrayField(TEXT("nodes"),Descs);R->SetArrayField(TEXT("errors"),Errors);
 }else if(A==TEXT("export_graph")){
  auto G=Graph(B,S(O,TEXT("graph")));if(!G)return Fail(TEXT("Graph missing"));
  TSet<UObject*> Nodes;for(auto X:G->Nodes)Nodes.Add(X);
  FString Text;FEdGraphUtilities::ExportNodesToText(Nodes,Text);
  R->SetStringField(TEXT("text"),Text);return Out(R);
 }else if(A==TEXT("import_function")){
  const FString Name=S(O,TEXT("graph"));if(Graph(B,Name))return Fail(TEXT("Refusing to replace existing graph: ")+Name);
  auto G=FBlueprintEditorUtils::CreateNewGraph(B,FName(Name),UEdGraph::StaticClass(),UEdGraphSchema_K2::StaticClass());
  FBlueprintEditorUtils::AddFunctionGraph(B,G,true,static_cast<UFunction*>(nullptr));
  auto Old=G->Nodes;for(auto X:Old)G->RemoveNode(X);
  TSet<UEdGraphNode*> Imported;FEdGraphUtilities::ImportNodesFromText(G,S(O,TEXT("text")),Imported);
  R->SetNumberField(TEXT("imported_nodes"),Imported.Num());
 }else if(A==TEXT("layout")){
  // Editor presentation only: retain graph structure, pin links and node GUIDs.
  auto G=Graph(B,S(O,TEXT("graph"),TEXT("EventGraph")));
  if(!G)return Fail(TEXT("Graph missing"));
  for(auto V:O->GetArrayField(TEXT("nodes"))){
   auto Q=V->AsObject();const FString Id=S(Q,TEXT("id"));
   UEdGraphNode* Found=nullptr;
   for(auto X:G->Nodes)if(X->NodeGuid.ToString()==Id){Found=X;break;}
   if(!Found)return Fail(TEXT("Layout node missing: ")+Id);
   if(Q->HasField(TEXT("x")))Found->NodePosX=N(Q,TEXT("x"));
   if(Q->HasField(TEXT("y")))Found->NodePosY=N(Q,TEXT("y"));
   if(Q->HasField(TEXT("comment")))Found->NodeComment=S(Q,TEXT("comment"));
   if(auto Comment=Cast<UEdGraphNode_Comment>(Found)){
    if(Q->HasField(TEXT("w")))Comment->NodeWidth=N(Q,TEXT("w"));
    if(Q->HasField(TEXT("h")))Comment->NodeHeight=N(Q,TEXT("h"));
   }
  }
 }else if(A==TEXT("inspect")){
  // Read-only designer inventory supports language and preservation audits.
  if(auto WidgetBP=Cast<UWidgetBlueprint>(B))if(WidgetBP->WidgetTree){
   TArray<TSharedPtr<FJsonValue>> Widgets;
   WidgetBP->WidgetTree->ForEachWidget([&](UWidget* Widget){
    J Item=MakeShared<FJsonObject>();
    Item->SetStringField(TEXT("name"),Widget->GetName());
    Item->SetStringField(TEXT("class"),Widget->GetClass()->GetPathName());
    if(auto TextProperty=FindFProperty<FTextProperty>(Widget->GetClass(),TEXT("Text")))
     Item->SetStringField(TEXT("text"),TextProperty->GetPropertyValue_InContainer(Widget).ToString());
    Item->SetStringField(TEXT("tooltip"),Widget->GetToolTipText().ToString());
    if(auto Slot=Cast<UCanvasPanelSlot>(Widget->Slot)){
     const FVector2D Position=Slot->GetPosition(),Size=Slot->GetSize(),Alignment=Slot->GetAlignment();
     Item->SetNumberField(TEXT("x"),Position.X);Item->SetNumberField(TEXT("y"),Position.Y);
     Item->SetNumberField(TEXT("width"),Size.X);Item->SetNumberField(TEXT("height"),Size.Y);
     Item->SetNumberField(TEXT("alignment_x"),Alignment.X);Item->SetNumberField(TEXT("alignment_y"),Alignment.Y);
    }
    Widgets.Add(MakeShared<FJsonValueObject>(Item));
   });
   R->SetArrayField(TEXT("widgets"),Widgets);
  }
  R->SetStringField(TEXT("parent"),B->ParentClass?B->ParentClass->GetPathName():TEXT(""));
  TArray<TSharedPtr<FJsonValue>> Vars;for(const auto& V:B->NewVariables){J Q=MakeShared<FJsonObject>();Q->SetStringField(TEXT("name"),V.VarName.ToString());Q->SetStringField(TEXT("default"),V.DefaultValue);Vars.Add(MakeShared<FJsonValueObject>(Q));}R->SetArrayField(TEXT("variables"),Vars);
  TArray<TSharedPtr<FJsonValue>> Interfaces;for(const auto& I:B->ImplementedInterfaces)if(I.Interface)Interfaces.Add(MakeShared<FJsonValueString>(I.Interface->GetPathName()));R->SetArrayField(TEXT("interfaces"),Interfaces);
  TArray<UEdGraph*> AllGraphs;B->GetAllGraphs(AllGraphs);
  TArray<TSharedPtr<FJsonValue>> Gs;for(auto G:AllGraphs){J Jg=MakeShared<FJsonObject>();Jg->SetStringField(TEXT("name"),G->GetName());TArray<TSharedPtr<FJsonValue>> Ns;for(auto X:G->Nodes){auto D=Describe(X);D->SetStringField(TEXT("id"),X->NodeGuid.ToString());D->SetStringField(TEXT("node_class"),X->GetClass()->GetName());D->SetStringField(TEXT("comment"),X->NodeComment);
  if(auto Call=Cast<UK2Node_CallFunction>(X)){D->SetStringField(TEXT("function"),Call->FunctionReference.GetMemberName().ToString());if(auto Fn=Call->GetTargetFunction())D->SetStringField(TEXT("function_owner"),Fn->GetOuterUClass()->GetPathName());}
  TArray<TSharedPtr<FJsonValue>> Edges;for(auto P:X->Pins){if(P->DefaultObject)D->SetStringField(TEXT("object_")+P->PinName.ToString(),P->DefaultObject->GetPathName());for(auto L:P->LinkedTo){J E=MakeShared<FJsonObject>();E->SetStringField(TEXT("pin"),P->PinName.ToString());E->SetStringField(TEXT("direction"),P->Direction==EGPD_Output?TEXT("out"):TEXT("in"));E->SetStringField(TEXT("node"),L->GetOwningNode()->NodeGuid.ToString());E->SetStringField(TEXT("other_pin"),L->PinName.ToString());Edges.Add(MakeShared<FJsonValueObject>(E));}}D->SetArrayField(TEXT("edges"),Edges);
  Ns.Add(MakeShared<FJsonValueObject>(D));}Jg->SetArrayField(TEXT("nodes"),Ns);Gs.Add(MakeShared<FJsonValueObject>(Jg));}R->SetArrayField(TEXT("graphs"),Gs);
 }else if(A==TEXT("focus")){
  auto G=Graph(B,S(O,TEXT("graph"),TEXT("EventGraph")));if(G){FKismetEditorUtilities::BringKismetToFocusAttentionOnObject(G);auto Instance=GEditor->GetEditorSubsystem<UAssetEditorSubsystem>()->FindEditorForAsset(B,false);if(Instance){auto Ed=static_cast<FBlueprintEditor*>(Instance);Ed->SetViewLocation(FVector2D(N(O,TEXT("x"),-100),N(O,TEXT("y"),-100)),N(O,TEXT("zoom"),0.75));if(S(O,TEXT("mode"))==TEXT("defaults"))Ed->StartEditingDefaults();if(S(O,TEXT("mode"))==TEXT("designer"))Ed->SetCurrentMode(FName(TEXT("DesignerName")));}}
 }
 if(A!=TEXT("inspect")&&A!=TEXT("focus")){FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(B);FCompilerResultsLog Log;FKismetEditorUtilities::CompileBlueprint(B,EBlueprintCompileOptions::None,&Log);R->SetNumberField(TEXT("compile_errors"),Log.NumErrors);R->SetNumberField(TEXT("compile_warnings"),Log.NumWarnings);TArray<TSharedPtr<FJsonValue>> Ms;for(auto M:Log.Messages)Ms.Add(MakeShared<FJsonValueString>(M->ToText().ToString()));R->SetArrayField(TEXT("messages"),Ms);B->MarkPackageDirty();}
 return Out(R);
}
