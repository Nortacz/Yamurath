/** Ukoly hrace: cast ACombatPlayerController, ktera drzi postup a odmeny. Obsah je v tabulce DT_Quests. */
#include "Blueprint/UserWidget.h"
#include "Combat/KeyBindings.h"
#include "Combat/Language.h"
#include "Combat/MetinHUD.h"
#include "Combat/QuestRow.h"
#include "Combat/SInventoryPanel.h"
#include "Combat/STalkPanel.h"
#include "CombatGameMode.h"
#include "CombatPlayerController.h"
#include "Components/WidgetComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "World/FlashEffect.h"
#include "World/Smith.h"

static const FLinearColor QuestGold(1.0f, 0.8f, 0.2f);
static constexpr double VisitDistance = 2500.0;

static int32 GetToday()
{
	return static_cast<int32>(FDateTime::Now().GetTicks() / ETimespan::TicksPerDay);
}

const UDataTable* ACombatPlayerController::GetQuestTable() const
{
	const ACombatGameMode* Mode = GetWorld()->GetAuthGameMode<ACombatGameMode>();
	return Mode ? Mode->QuestTable.Get() : nullptr;
}

const FQuestRow* ACombatPlayerController::FindQuest(FName Quest) const
{
	const UDataTable* Table = GetQuestTable();
	return Table && !Quest.IsNone() ? Table->FindRow<FQuestRow>(Quest, TEXT("FindQuest"), false) : nullptr;
}

EQuestState ACombatPlayerController::GetQuestState(FName Quest) const
{
	const FQuestRow* Row = FindQuest(Quest);
	if (!Row)
	{
		return EQuestState::Locked;
	}
	if (const int32* Progress = ActiveQuests.Find(Quest))
	{
		return *Progress >= Row->Count ? EQuestState::Ready : EQuestState::Active;
	}
	if (const int32* Day = DoneQuests.Find(Quest); Day && (!Row->bDaily || *Day == GetToday()))
	{
		return EQuestState::Done;
	}
	return Level >= Row->Level && (Row->After.IsNone() || DoneQuests.Contains(Row->After)) ? EQuestState::Offered : EQuestState::Locked;
}

FName ACombatPlayerController::GetQuestOf(const ASmith* Person) const
{
	const UDataTable* Table = GetQuestTable();
	FName Best;
	int32 BestRank = 0;

	if (Table && Person)
	{
		Table->ForeachRow<FQuestRow>(TEXT("GetQuestOf"), [&](const FName& Quest, const FQuestRow& Row)
		{
			const FName Receiver = Row.Receiver.IsNone() ? Row.Giver : Row.Receiver;
			if (Row.Giver != Person->Id && Receiver != Person->Id)
			{
				return;
			}
			const EQuestState State = GetQuestState(Quest);
			// splneny ukol ma prednost pred nabidkou a ta pred tim, na kterem se pracuje
			const int32 Rank = State == EQuestState::Ready && Receiver == Person->Id ? 3
				: State == EQuestState::Offered && Row.Giver == Person->Id ? 2
				: State == EQuestState::Active || State == EQuestState::Ready ? 1 : 0;
			if (Rank > BestRank)
			{
				Best = Quest;
				BestRank = Rank;
			}
		});
	}
	return Best;
}

FString ACombatPlayerController::DescribeQuest(FName Quest) const
{
	const FQuestRow* Row = FindQuest(Quest);
	const int32* Progress = ActiveQuests.Find(Quest);
	if (!Row)
	{
		return FString();
	}
	if (Progress && *Progress >= Row->Count)
	{
		const FName Receiver = Row->Receiver.IsNone() ? Row->Giver : Row->Receiver;
		for (TActorIterator<ASmith> It(GetWorld()); It; ++It)
		{
			if (It->Id == Receiver)
			{
				return Row->Count > 0 ? Tr(TEXT("Splněno, vrať se: {0}"), { Tr(It->Title) }) : Tr(Row->Task);
			}
		}
	}
	return Row->Count > 1 ? FString::Printf(TEXT("%s  %d / %d"), *Tr(Row->Task), Progress ? *Progress : 0, Row->Count) : Tr(Row->Task);
}

int32 ACombatPlayerController::GetQuestXP(const FQuestRow& Row) const
{
	return Row.bDaily ? FMath::RoundToInt(Row.XP * FMath::Pow(XPGrowth, static_cast<float>(Level - Row.Level))) : Row.XP;
}

int32 ACombatPlayerController::GetQuestYang(const FQuestRow& Row) const
{
	return Row.bDaily ? FMath::RoundToInt(Row.Yang * (1.0f + 0.15f * (Level - Row.Level))) : Row.Yang;
}

void ACombatPlayerController::QuestEvent(EQuestKind Kind, FName What)
{
	bool bChanged = false;
	for (TPair<FName, int32>& Quest : ActiveQuests)
	{
		const FQuestRow* Row = FindQuest(Quest.Key);
		if (!Row || Row->Kind != Kind || Quest.Value >= Row->Count || (!Row->Targets.IsEmpty() && !Row->Targets.Contains(What)))
		{
			continue;
		}
		if (++Quest.Value >= Row->Count)
		{
			AMetinHUD::ShowMessage(this, Tr(TEXT("Úkol splněn: {0}"), { Tr(Row->Title) }), QuestGold);
			ACombatGameMode::PlaySfx(GetPawn(), FName("Level"), 0.5f, 1.25f);
		}
		bChanged = true;
	}
	if (bChanged && TalkPanel)
	{
		TalkPanel->Refresh();
	}
}

void ACombatPlayerController::CheckVisits()
{
	if (const APawn* Hero = GetPawn())
	{
		const FVector2D Here(Hero->GetActorLocation());
		for (TPair<FName, int32>& Quest : ActiveQuests)
		{
			const FQuestRow* Row = FindQuest(Quest.Key);
			if (Row && Row->Kind == EQuestKind::Visit && Quest.Value < Row->Count && FVector2D::Distance(Here, Row->Place) < VisitDistance)
			{
				Quest.Value = Row->Count;
				AMetinHUD::ShowMessage(this, Tr(TEXT("Úkol splněn: {0}"), { Tr(Row->Title) }), QuestGold);
				ACombatGameMode::PlaySfx(Hero, FName("Level"), 0.5f, 1.25f);
				if (TalkPanel)
				{
					TalkPanel->Refresh();
				}
			}
		}
	}
}

void ACombatPlayerController::AcceptQuest(FName Quest)
{
	if (GetQuestState(Quest) == EQuestState::Offered)
	{
		ActiveQuests.Add(Quest, 0);
		AMetinHUD::ShowMessage(this, Tr(TEXT("Nový úkol: {0} (deník {1})"), { Tr(FindQuest(Quest)->Title), KeyBindings::GetName(EGameKey::Journal) }), QuestGold);
		ACombatGameMode::PlaySfx(GetPawn(), FName("Vec"), 0.6f, 1.1f);
		RefreshPanel();
	}
}

void ACombatPlayerController::FinishQuest(FName Quest)
{
	const FQuestRow* Row = FindQuest(Quest);
	if (GetQuestState(Quest) != EQuestState::Ready)
	{
		return;
	}
	if (!Row->Item.IsNone() && !AddItem(Row->Item, FBonusList::Roll(Row->ItemBonuses, GetItemLevel(Row->Item), IsWeapon(Row->Item))))
	{
		return;
	}

	// GainXP zmeni level, odmena se musi spocitat pred nim
	const int32 RewardXP = GetQuestXP(*Row);
	Yang += GetQuestYang(*Row);
	ActiveQuests.Remove(Quest);
	DoneQuests.Add(Quest, GetToday());
	ACombatGameMode::PlaySfx(GetPawn(), FName("Mince"), 0.7f);
	if (GetPawn())
	{
		AFlashEffect::SpawnLight(GetPawn(), QuestGold, 45.0f, 900.0f, 0.9f);
	}
	GainXP(RewardXP);
	RefreshPanel();
}

ASmith* ACombatPlayerController::FindPerson() const
{
	ASmith* Nearest = nullptr;
	double Best = ASmith::TalkDistance;
	for (TActorIterator<ASmith> It(GetWorld()); It && GetPawn(); ++It)
	{
		const double Distance = FVector::Dist(It->GetActorLocation(), GetPawn()->GetActorLocation());
		if (Distance < Best)
		{
			Best = Distance;
			Nearest = *It;
		}
	}
	return Nearest;
}

/** Jmenovka je kreslena na obrazovku, skryti postavy ji neschova a za kamerou by visela v rohu. Jen zpruhlednit, schovani by ji slozilo znovu s vychozim pruhem */
static void ShowNameplate(APawn* Hero, bool bShow)
{
	const UWidgetComponent* Plate = Hero ? Hero->FindComponentByClass<UWidgetComponent>() : nullptr;
	if (UUserWidget* Label = Plate ? Plate->GetUserWidgetObject() : nullptr)
	{
		Label->SetRenderOpacity(bShow ? 1.0f : 0.0f);
	}
}

void ACombatPlayerController::OpenTalk(ASmith* Person)
{
	CloseTalk();
	if (InventoryPanel)
	{
		TogglePanel(bSmithOpen);
	}
	if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport(); Viewport && !TitlePanel)
	{
		TalkPanel = SNew(STalkPanel, this, Person);
		Viewport->AddViewportWidgetContent(TalkPanel.ToSharedRef());
		if (Person)
		{
			Person->ShowPortrait(true);
			SetViewTargetWithBlend(Person, 0.45f, VTBlend_EaseInOut, 2.0f);
			// hrdina stoji mezi kamerou a tvari
			HiddenActors.AddUnique(GetPawn());
			ShowNameplate(GetPawn(), false);
		}
	}
}

void ACombatPlayerController::CloseTalk()
{
	if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport(); Viewport && TalkPanel)
	{
		Viewport->RemoveViewportWidgetContent(TalkPanel.ToSharedRef());
		if (ASmith* Person = TalkPanel->GetPerson())
		{
			Person->ShowPortrait(false);
			HiddenActors.Reset();
			if (GetPawn())
			{
				ShowNameplate(GetPawn(), true);
				SetViewTargetWithBlend(GetPawn(), 0.35f, VTBlend_EaseInOut, 2.0f);
			}
		}
	}
	TalkPanel.Reset();
}

void ACombatPlayerController::ToggleJournal()
{
	const bool bOpen = !TalkPanel || TalkPanel->GetPerson();
	CloseTalk();
	if (bOpen)
	{
		OpenTalk(nullptr);
	}
}
