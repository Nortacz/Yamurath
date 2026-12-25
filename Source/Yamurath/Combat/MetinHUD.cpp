#include "Combat/MetinHUD.h"
#include "Combat/KeyBindings.h"
#include "Combat/Language.h"
#include "CanvasItem.h"
#include "Combat/StatsComponent.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "CombatCharacter.h"
#include "CombatPlayerController.h"
#include "Engine/Font.h"
#include "UObject/ConstructorHelpers.h"
#include "World/LootPickup.h"
#include "World/MetinStone.h"
#include "World/Monster.h"
#include "World/Smith.h"

static constexpr float DamageNumberLifetime = 0.9f;
static constexpr float DamageNumberRise = 90.0f;
static constexpr float MessageLifetime = 2.5f;
static constexpr float LabelDistance = 2500.0f;

AMetinHUD::AMetinHUD()
{
	static ConstructorHelpers::FObjectFinder<UFont> Roboto(TEXT("/Engine/EngineFonts/Roboto"));
	LabelFont = Roboto.Object;
}

static AMetinHUD* FindHUD(const UObject* Context)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	return PC ? PC->GetHUD<AMetinHUD>() : nullptr;
}

void AMetinHUD::ShowDamage(const AActor* Victim, const FVector& Location, float Damage)
{
	if (AMetinHUD* HUD = FindHUD(Victim))
	{
		// maly rozptyl, aby se cisla pri zasahu cele smecky neprekryvala
		const FVector Offset(FMath::FRandRange(-20.0f, 20.0f), FMath::FRandRange(-20.0f, 20.0f), 40.0f);
		const FLinearColor Color = Victim->ActorHasTag(FName("Player")) ? FLinearColor(1.0f, 0.15f, 0.1f) : FLinearColor(1.0f, 0.85f, 0.2f);

		HUD->Numbers.Add({ Location + Offset, FString::FromInt(FMath::RoundToInt(Damage)), Color, HUD->GetWorld()->GetTimeSeconds() });
	}
}

void AMetinHUD::ShowMessage(const UObject* World, const FString& Text, const FLinearColor& Color)
{
	if (AMetinHUD* HUD = FindHUD(World))
	{
		HUD->Message = Text;
		HUD->MessageColor = Color;
		HUD->MessageTime = HUD->GetWorld()->GetTimeSeconds();
	}
}

void AMetinHUD::DrawLabel(const FString& Text, const FVector2D& Position, const FLinearColor& Color, int32 Size)
{
	const int32 ScaledSize = FMath::Max(7, FMath::RoundToInt(Size * Canvas->ClipY / 1080.0f));
	FCanvasTextItem Item(Position, FText::FromString(Text), LabelFont, Color);
	Item.SlateFontInfo = FSlateFontInfo(LabelFont, ScaledSize, FName("Bold"));
	Item.bCentreX = true;
	Item.EnableShadow(FLinearColor(0.0f, 0.0f, 0.0f, Color.A));
	Canvas->DrawItem(Item);
}

void AMetinHUD::DrawNameplate(const UStatsComponent* Stats, const FVector& Location, bool bAngry)
{
	const FVector Screen = Project(Location);
	if (Screen.Z <= 0.0f)
	{
		return;
	}

	DrawLabel(FString::Printf(TEXT("Lv %d  %s"), Stats->Level, *Tr(Stats->DisplayName)), FVector2D(Screen.X, Screen.Y - 24.0f), bAngry ? FLinearColor(1.0f, 0.35f, 0.25f) : FLinearColor(1.0f, 0.95f, 0.8f), 11);

	if (Stats->HP < Stats->MaxHP)
	{
		const float Width = 80.0f * Canvas->ClipY / 1080.0f;
		DrawRect(FLinearColor(0.0f, 0.0f, 0.0f, 0.6f), Screen.X - Width * 0.5f - 1.0f, Screen.Y - 1.0f, Width + 2.0f, 7.0f);
		DrawRect(FLinearColor(0.8f, 0.08f, 0.05f), Screen.X - Width * 0.5f, Screen.Y, Width * Stats->GetHPPercent(), 5.0f);
	}
}

void AMetinHUD::DrawHUD()
{
	Super::DrawHUD();

	const double Now = GetWorld()->GetTimeSeconds();
	const APawn* Player = GetOwningPawn();
	const ACombatPlayerController* PC = Cast<ACombatPlayerController>(GetOwningPlayerController());
	const FVector Eye = Player ? Player->GetActorLocation() : FVector::ZeroVector;

	if (const ACombatCharacter* Hero = Cast<ACombatCharacter>(Player); Hero && !Hero->GetStats()->IsDead())
	{
		DrawNameplate(Hero->GetStats(), Eye + FVector(0.0f, 0.0f, Hero->GetSimpleCollisionHalfHeight() + 30.0f), false);
	}

	for (TActorIterator<AMonster> It(GetWorld()); It; ++It)
	{
		if (!It->GetStats()->IsDead() && FVector::DistSquared(Eye, It->GetActorLocation()) < FMath::Square(LabelDistance))
		{
			DrawNameplate(It->GetStats(), It->GetActorLocation() + FVector(0.0f, 0.0f, It->GetSimpleCollisionHalfHeight() + 30.0f), It->IsAngry());
		}
	}

	for (TActorIterator<AMetinStone> It(GetWorld()); It; ++It)
	{
		// vysoky kamen by jmenovkou prekryl ukazatel cile, ktery ukazuje totez
		const bool bIsTarget = PC && PC->GetTarget() == It->GetStats();
		if (!bIsTarget && !It->GetStats()->IsDead() && FVector::DistSquared(Eye, It->GetActorLocation()) < FMath::Square(LabelDistance * 2.0f))
		{
			DrawNameplate(It->GetStats(), It->GetActorLocation() + FVector(0.0f, 0.0f, 420.0f), false);
		}
	}

	// pri rozhovoru je jmeno v okne a ostatni jmena by se pres postavu prekryvala
	const bool bTalking = PC && (PC->IsSmithOpen() || Cast<ASmith>(PC->GetViewTarget()));
	for (TActorIterator<ASmith> It(GetWorld()); It; ++It)
	{
		const FVector Screen = Project(It->GetActorLocation() + FVector(0.0f, 0.0f, 125.0f));
		const double Distance = FVector::Dist(Eye, It->GetActorLocation());
		if (Screen.Z > 0.0f && Distance < LabelDistance && !bTalking)
		{
			const FString Title = Tr(It->Title);
			DrawLabel(Distance < ASmith::TalkDistance ? Title + Tr(TEXT("  (stiskni {0})"), { KeyBindings::GetName(EGameKey::Use) }) : Title, FVector2D(Screen.X, Screen.Y), FLinearColor(0.55f, 0.9f, 1.0f), 13);

			// vykricnik = ma novy ukol, otaznik = ceka na splneni
			const EQuestState State = PC ? PC->GetQuestState(PC->GetQuestOf(*It)) : EQuestState::Locked;
			if (State == EQuestState::Offered || State == EQuestState::Ready || State == EQuestState::Active)
			{
				const float Up = (46.0f + 5.0f * FMath::Sin(static_cast<float>(Now) * 3.0f)) * Canvas->ClipY / 1080.0f;
				DrawLabel(State == EQuestState::Offered ? TEXT("!") : TEXT("?"), FVector2D(Screen.X, Screen.Y - Up), State == EQuestState::Active ? FLinearColor(0.6f, 0.6f, 0.6f) : FLinearColor(1.0f, 0.75f, 0.1f), 30);
			}
		}
	}

	for (TActorIterator<ALootPickup> It(GetWorld()); It; ++It)
	{
		const FVector Screen = Project(It->GetActorLocation() + FVector(0.0f, 0.0f, 35.0f));
		if (Screen.Z > 0.0f && FVector::DistSquared(Eye, It->GetActorLocation()) < FMath::Square(LabelDistance))
		{
			DrawLabel(It->Label, FVector2D(Screen.X, Screen.Y), It->Type >= ELootType::Weapon ? FBonusList::GetColor(It->Bonuses.List.Num()) : FLinearColor(0.75f, 1.0f, 0.75f), 10);
		}
	}

	Numbers.RemoveAll([Now](const FDamageNumber& Number) { return Now - Number.SpawnTime > DamageNumberLifetime; });

	for (const FDamageNumber& Number : Numbers)
	{
		const float Age = static_cast<float>(Now - Number.SpawnTime) / DamageNumberLifetime;
		const FVector Screen = Project(Number.Location + FVector(0.0f, 0.0f, DamageNumberRise * Age));

		// Z je 0 pro body za kamerou
		if (Screen.Z > 0.0f)
		{
			DrawLabel(Number.Text, FVector2D(Screen.X, Screen.Y), Number.Color.CopyWithNewOpacity(1.0f - Age * Age), 20);
		}
	}

	const float MessageAge = static_cast<float>(Now - MessageTime) / MessageLifetime;
	if (MessageAge < 1.0f)
	{
		// okno kovare zakryva pravou tretinu obrazovky
		DrawLabel(Message, FVector2D(Canvas->ClipX * (PC && PC->IsSmithOpen() ? 0.32f : 0.5f), Canvas->ClipY * 0.2f), MessageColor.CopyWithNewOpacity(1.0f - FMath::Pow(MessageAge, 4.0f)), 36);
	}
}