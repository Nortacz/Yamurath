#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "ArmorRow.generated.h"

class USkeletalMesh;
class UStaticMesh;
class UTexture2D;

UENUM(BlueprintType)
enum class EArmorSlot : uint8
{
	Body,
	Helmet,
	Shield,
	Boots
};

/** Jeden kus zbroje v tabulce DT_Armor */
USTRUCT(BlueprintType)
struct FArmorRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Armor")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Armor")
	EArmorSlot Slot = EArmorSlot::Body;

	/** Od jakeho levelu se da nosit. Pada z monster kolem tohoto levelu */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Armor", meta=(ClampMin=1))
	int32 Level = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Armor")
	float Defense = 1.0f;

	/** Pricte se k maximu zivota */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Armor")
	float HP = 0.0f;

	/** Vzhled cele postavy, jen u zbroje na telo. Nacte se az pri obleceni, aby ostatni nezabiraly pamet grafiky */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Armor")
	TSoftObjectPtr<USkeletalMesh> Mesh;

	/** Helma na hlave */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Armor")
	TObjectPtr<UStaticMesh> HeadMesh;

	/** Obrazek do inventare, zbroj na telo je dve policka vysoka */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Armor")
	TObjectPtr<UTexture2D> Icon;
};
