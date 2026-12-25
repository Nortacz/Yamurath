#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "StatsComponent.generated.h"

/** Staty bojovnika. Stejna komponenta je na hraci, nepratelich i panakovi. */
UCLASS(ClassGroup=(Combat), meta=(BlueprintSpawnableComponent))
class UStatsComponent : public UActorComponent
{
	GENERATED_BODY()

public:

	/** Jmeno nad hlavou a v ukazateli cile */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats", meta=(ClampMin=1))
	int32 Level = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats", meta=(ClampMin=1))
	float MaxHP = 100.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats", meta=(ClampMin=0))
	float MaxMP = 50.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats", meta=(ClampMin=0))
	float Attack = 10.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats", meta=(ClampMin=0))
	float Defense = 2.0f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Stats")
	float HP = 100.0f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Stats")
	float MP = 50.0f;

	/** Doplni HP a MP na maximum */
	UFUNCTION(BlueprintCallable, Category="Stats")
	void Refill();

	/** Odecte obranu i HP a ukaze cislo poskozeni. Vraci skutecne poskozeni, 0 pro mrtveho. */
	float TakeHit(float RawDamage, const FVector& HitLocation);

	UFUNCTION(BlueprintPure, Category="Stats")
	bool IsDead() const { return HP <= 0.0f; }

	UFUNCTION(BlueprintPure, Category="Stats")
	float GetHPPercent() const { return HP / MaxHP; }
};
