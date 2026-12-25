#pragma once

#include "CoreMinimal.h"
#include "CombatDamageable.h"
#include "Engine/DataTable.h"
#include "GameFramework/Character.h"
#include "World/MetinAnim.h"
#include "Monster.generated.h"

class UAnimSequence;
class USkeletalMesh;
class UStatsComponent;

/** Jeden druh monstra v tabulce DT_Monsters. Hodnoty jsou pro level 1, s levelem rostou. */
USTRUCT(BlueprintType)
struct FMonsterRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Monster")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Monster")
	float HP = 50.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Monster")
	float Attack = 10.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Monster")
	float Defense = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Monster", meta=(Units="cm/s"))
	float Speed = 420.0f;

	/** Vzdalenost stredu postav, ze ktere zautoci */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Monster", meta=(Units="cm"))
	float AttackRange = 150.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Monster", meta=(Units="s"))
	float AttackCooldown = 1.6f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Monster")
	float Scale = 1.0f;

	/** 1 = odleti jako vlk, 0 = boss, se kterym uder nehne */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Monster")
	float Knockback = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Reward")
	int32 XP = 10;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Reward")
	int32 Yang = 10;

	/** Radek mece z DT_Weapons, ktery muze vypadnout */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Reward")
	FName WeaponDrop;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Reward", meta=(ClampMin=0, ClampMax=1))
	float WeaponDropChance = 0.0f;

	/** Prepise material modelu, prazdne = puvodni vzhled */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Look")
	TObjectPtr<UMaterialInterface> Material;

	/** Vyska stredu tela nad zemi, podle ni je velka i kapsle */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Look", meta=(ClampMin=30, Units="cm"))
	float HalfHeight = 90.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Look")
	TObjectPtr<USkeletalMesh> SkeletalMesh;

	/** Kam model kouka a jak je velky proti hre */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Look")
	float MeshYaw = -90.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Look")
	float MeshScale = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Look")
	FMoveSet Moves;

	/** Pri kazdem utoku se vybere jedna nahodne */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Look")
	TArray<TObjectPtr<UAnimSequence>> Attacks;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Look")
	TObjectPtr<UAnimSequence> Hit;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Look")
	TObjectPtr<UAnimSequence> Death;

	/** Za jak dlouho od zacatku utoku dopadne rana */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Look", meta=(ClampMin=0.1, Units="s"))
	float WindupTime = 0.35f;
};

/** Monstrum rizene tabulkou. Ma vlastni jednoduchou AI bez StateTree, aby jich mohlo byt hodne i na starem pocitaci. */
UCLASS()
class AMonster : public ACharacter, public ICombatDamageable
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStatsComponent> Stats;

	UPROPERTY()
	FMonsterRow Row;

	UPROPERTY()
	TObjectPtr<UMetinAnim> Anim;

public:

	AMonster();

	/** Vytvori monstrum na zemi pobliz mista. Zurive jde po hraci hned. */
	static AMonster* Spawn(UWorld* World, FName RowName, int32 Level, const FVector& Near, bool bAngry);

	/** Radek z DT_Monsters, podle nej se pocitaji bonusy a ukoly */
	FName Kind;

	bool IsOrc() const { return Kind.ToString().StartsWith(TEXT("Orc")); }

	/** Najde zem pod mistem, stromy a kameny preskoci */
	static FVector FindGround(const UWorld* World, const FVector& Location);

	void Stun(float Seconds);

	const UStatsComponent* GetStats() const { return Stats; }

	bool IsAngry() const { return bAngry; }
	void Enrage() { bAngry = true; }

	virtual void Tick(float DeltaSeconds) override;

	virtual void ApplyDamage(float Damage, AActor* DamageCauser, const FVector& DamageLocation, const FVector& DamageImpulse) override;
	virtual void HandleDeath() override;
	virtual void ApplyHealing(float Healing, AActor* Healer) override {}
	virtual void NotifyDanger(const FVector& DangerLocation, AActor* DangerSource) override {}

protected:

	virtual void BeginPlay() override;

private:

	void Think(float DeltaSeconds);
	void Walk(const FVector& Target, float SpeedScale);
	bool IsPathClear(const FVector& Direction, float Distance) const;
	void Strike(APawn* Player);

	FVector Home = FVector::ZeroVector;
	FVector WanderTarget = FVector::ZeroVector;
	bool bAngry = false;
	float NextWander = 0.0f;
	float StunLeft = 0.0f;
	float CooldownLeft = 0.0f;
	float WindupLeft = 0.0f;

	/** Uhel, o ktery prave uhyba prekazce, a strana, kterou zkousi prvni */
	float DetourAngle = 0.0f;
	float DetourSide = 1.0f;
	double NextLook = 0.0;
};