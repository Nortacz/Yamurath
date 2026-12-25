#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MonsterPack.generated.h"

class AMonster;

/** Smecka na mape. Monstra existuji jen kdyz je hrac pobliz, takze velka mapa nic nestoji. */
UCLASS()
class AMonsterPack : public AActor
{
	GENERATED_BODY()

public:

	AMonsterPack();

	/** Radek z DT_Monsters */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pack")
	FName Monster = FName("Wolf");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pack", meta=(ClampMin=1, ClampMax=30))
	int32 Count = 4;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pack", meta=(ClampMin=1))
	int32 Level = 1;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pack", meta=(Units="cm"))
	float Radius = 450.0f;

	/** Za jak dlouho se vybita smecka vrati */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pack", meta=(Units="s"))
	float RespawnDelay = 25.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pack", meta=(Units="cm"))
	float WakeDistance = 6500.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pack", meta=(Units="cm"))
	float SleepDistance = 8500.0f;

	/** Cela smecka zautoci na hrace */
	void Enrage() const;

protected:

	virtual void BeginPlay() override;

private:

	void Update();

	TArray<TWeakObjectPtr<AMonster>> Alive;
	int32 Spawned = 0;
	double ReadyTime = 0.0;
	FTimerHandle Timer;
};