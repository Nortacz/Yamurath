#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "WeaponRow.generated.h"

class UStaticMesh;
class UTexture2D;

/** Jeden mec v tabulce DT_Weapons */
USTRUCT(BlueprintType)
struct FWeaponRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Weapon")
	FText DisplayName;

	/** Podle nej kovar pocita cenu vylepseni */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Weapon", meta=(ClampMin=1))
	int32 Level = 1;

	/** Pricte se k utoku postavy */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Weapon")
	float Damage = 10.0f;

	/** Delka cepele, tedy i dosah zasahu */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Weapon", meta=(Units="cm"))
	float Reach = 100.0f;

	/** Rychlost animace utoku, 1 = normalni */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Weapon")
	float AttackSpeed = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Weapon")
	TObjectPtr<UStaticMesh> Mesh;

	/** Obrazek do inventare, tri policka vysoky */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Weapon")
	TObjectPtr<UTexture2D> Icon;
};
