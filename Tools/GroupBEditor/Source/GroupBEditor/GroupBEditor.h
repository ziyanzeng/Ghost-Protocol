#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GroupBEditor.generated.h"
UCLASS()
class GROUPBEDITOR_API UGroupBEditorLibrary : public UBlueprintFunctionLibrary {
 GENERATED_BODY()
public:
 UFUNCTION(BlueprintCallable, Category="Group B Editor") static FString Run(const FString& Json);
};
