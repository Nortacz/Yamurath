#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Scatter.generated.h"

class UHierarchicalInstancedStaticMeshComponent;

/** Stovky stromu, kamenu nebo travy vykreslene naraz jako jeden model. */
UCLASS()
class AScatter : public AActor
{
	GENERATED_BODY()

public:

	AScatter();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Scatter")
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Instances;

	/** Na nizsi kvalite grafiky instance proridnou, na nejnizsi zmizi. Pro travu, ne pro stromy s kolizi. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Scatter")
	bool bThinOutOnLowQuality = false;

protected:

	virtual void BeginPlay() override;
};