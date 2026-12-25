#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "SkillsComponent.generated.h"

class ACombatCharacter;

USTRUCT(BlueprintType)
struct FSkill
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill")
	FText Name;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill")
	float Mana = 10.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill", meta=(Units="s"))
	float Cooldown = 5.0f;

	/** Nasobek bezneho poskozeni */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill")
	float Power = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill", meta=(Units="cm"))
	float Radius = 200.0f;

	double ReadyTime = 0.0;
};

/** Ctyri skilly valecnika: 1 Aura mece, 2 Tocivy sek, 3 Vypad, 4 Uder do zeme */
UCLASS(ClassGroup=(Combat))
class USkillsComponent : public UActorComponent
{
	GENERATED_BODY()

public:

	USkillsComponent();

	/** Poradi je pevne: aura, tocivy sek, vypad, uder do zeme */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, EditFixedSize, Category="Skills")
	TArray<FSkill> Skills;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skills", meta=(Units="s"))
	float AuraDuration = 15.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skills", meta=(Units="cm/s"))
	float DashSpeed = 2800.0f;

	/** Jak dlouho je nepritel omraceny po vypadu */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skills", meta=(Units="s"))
	float StunDuration = 2.0f;

	UFUNCTION(BlueprintCallable, Category="Skills")
	bool Use(int32 Index);

	/** Probiha pohybovy skill, bezny utok pocka */
	bool IsBusy() const { return Active != INDEX_NONE; }

	float GetDamageMultiplier() const;

	float GetCooldownLeft(int32 Index) const;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:

	void Finish();

	int32 Active = INDEX_NONE;
	int32 HitsDone = 0;
	float Age = 0.0f;
	double AuraEnd = 0.0;
	bool bAuraVisible = false;
	FRotator MeshRotation = FRotator::ZeroRotator;
	TSet<TWeakObjectPtr<AActor>> DashHits;
};