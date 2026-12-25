#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FlashEffect.generated.h"

class UDecalComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;

/** Kratky svetelny efekt: model se zvetsi a zhasne. Jeden model bez castic, takze ho utahne i slaba grafika. */
UCLASS()
class AFlashEffect : public AActor
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Mesh;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> Material;

	/** Ozari zem, stromy i postavy kolem, pri lepsich stinech od nich vrha i stiny */
	UPROPERTY()
	TObjectPtr<UPointLightComponent> Light;

	/** Svitici kruh se znaky na zemi, kopiruje i svah */
	UPROPERTY()
	TObjectPtr<UDecalComponent> Seal;

public:

	AFlashEffect();

	static void Spawn(UWorld* World, UStaticMesh* Shape, const FVector& Location, const FLinearColor& Color, const FVector& StartScale, const FVector& EndScale, float Duration, AActor* Follow = nullptr);

	/** Jen svetlo: naraz se rozsviti a plynule zhasne. Brightness je v kandelach. */
	static void SpawnLight(AActor* Source, const FLinearColor& Color, float Brightness, float Radius, float Duration, bool bFollow = true);

	/** Kouzelny kruh pod nohama; obrazek je jeden ze znaku z Tools/make_ui.py */
	static void SpawnSeal(AActor* Source, FName Sign, const FLinearColor& Color, float Radius, float Duration, bool bFollow = true);

	virtual void Tick(float DeltaSeconds) override;

private:

	FVector StartScale = FVector::OneVector;
	FVector EndScale = FVector::OneVector;
	float Duration = 1.0f;
	float Age = 0.0f;
	float Brightness = 0.0f;
};