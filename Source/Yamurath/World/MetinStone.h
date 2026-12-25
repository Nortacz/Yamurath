#pragma once

#include "CoreMinimal.h"
#include "CombatDamageable.h"
#include "GameFramework/Actor.h"
#include "MetinStone.generated.h"

class UStaticMeshComponent;
class UStatsComponent;

/** Kamen Metin: pri kazde ztrate casti zivota privola vlnu monster, po rozbiti vysype odmenu a casem se vrati. */
UCLASS()
class AMetinStone : public AActor, public ICombatDamageable
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Mesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStatsComponent> Stats;

public:

	AMetinStone();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Yamurath")
	FText StoneName;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Yamurath", meta=(ClampMin=1))
	int32 Level = 3;

	/** Zivot kamene na levelu 1, s levelem roste */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Yamurath")
	float BaseHP = 500.0f;

	/** Po kolika procentech ztraceneho zivota prijde dalsi vlna */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Yamurath", meta=(ClampMin=5, ClampMax=50))
	float WavePercent = 20.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Yamurath", meta=(ClampMin=1, ClampMax=12))
	int32 WaveSize = 4;

	/** Radky z DT_Monsters, kazda vlna vezme dalsi */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Yamurath")
	TArray<FName> WaveMonsters = { FName("Wolf") };

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Reward")
	int32 XP = 150;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Reward")
	int32 Yang = 200;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Reward")
	FName WeaponDrop;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Reward", meta=(ClampMin=0, ClampMax=1))
	float WeaponDropChance = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Yamurath", meta=(Units="s"))
	float RespawnDelay = 120.0f;

	const UStatsComponent* GetStats() const { return Stats; }

	int32 GetWavesSpawned() const { return WavesSpawned; }

	virtual void ApplyDamage(float Damage, AActor* DamageCauser, const FVector& DamageLocation, const FVector& DamageImpulse) override;
	virtual void HandleDeath() override;
	virtual void ApplyHealing(float Healing, AActor* Healer) override {}
	virtual void NotifyDanger(const FVector& DangerLocation, AActor* DangerSource) override {}

protected:

	virtual void BeginPlay() override;

private:

	void Restore();
	void SpawnWave();

	int32 WavesSpawned = 0;
	FTimerHandle RespawnTimer;
};