// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "Combat/ItemBonus.h"
#include "Combat/QuestRow.h"
#include "CombatPlayerController.generated.h"

class UInputMappingContext;
class ACombatCharacter;
class UDataTable;
class UInputAction;
class SWidget;
class IInputProcessor;
class UMetinHudWidget;
class UStatsComponent;
class USkeletalMesh;
class SInventoryPanel;
class STalkPanel;
class ASmith;
class SMetinMenu;
class SMetinTitle;
class ACameraActor;
class APointLight;

/**
 *  Simple Player Controller for a third person combat game
 *  Manages input mappings
 *  Respawns the player character at the checkpoint when it's destroyed
 */
UCLASS(abstract, Config="Game")
class ACombatPlayerController : public APlayerController
{
	GENERATED_BODY()

protected:

	/** Input mapping context for this player */
	UPROPERTY(EditAnywhere, Category="Input|Input Mappings")
	TArray<UInputMappingContext*> DefaultMappingContexts;

	/** Input Mapping Contexts */
	UPROPERTY(EditAnywhere, Category="Input|Input Mappings")
	TArray<UInputMappingContext*> MobileExcludedMappingContexts;

	/** Mobile controls widget to spawn */
	UPROPERTY(EditAnywhere, Category="Input|Touch Controls")
	TSubclassOf<UUserWidget> MobileControlsWidgetClass;

	/** Pointer to the mobile controls widget */
	UPROPERTY()
	TObjectPtr<UUserWidget> MobileControlsWidget;

	/** If true, the player will use UMG touch controls even if not playing on mobile platforms */
	UPROPERTY(EditAnywhere, Config, Category = "Input|Touch Controls")
	bool bForceTouchControls = false;

	/** Character class to respawn when the possessed pawn is destroyed */
	UPROPERTY(EditAnywhere, Category="Respawn")
	TSubclassOf<ACombatCharacter> CharacterClass;

	/** Transform to respawn the character at. Can be set to create checkpoints */
	FTransform RespawnTransform;

	/** Open/close inventory Input Action */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> InventoryAction;

	/** Skill Input Actions, in the order of the hotbar */
	UPROPERTY(EditAnywhere, Category="Input")
	TArray<TObjectPtr<UInputAction>> SkillActions;

	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> HealthPotionAction;

	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> ManaPotionAction;

	/** Pick up everything around Input Action */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> PickUpAction;

	/** Settings menu Input Action */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> MenuAction;

	/** HP, MP, XP and hotbar on the screen. Can be replaced by a Blueprint with its own look */
	UPROPERTY(EditAnywhere, Category="HUD")
	TSubclassOf<UMetinHudWidget> HudWidgetClass;

	UPROPERTY()
	TObjectPtr<UMetinHudWidget> HudWidget;

	/** XP needed for level 2, every other level needs XPGrowth times more */
	UPROPERTY(EditAnywhere, Category="Leveling", meta = (ClampMin = 1))
	float BaseXP = 100.0f;

	UPROPERTY(EditAnywhere, Category="Leveling", meta = (ClampMin = 1))
	float XPGrowth = 1.25f;

	/** Part of the maximum restored by one potion */
	UPROPERTY(EditAnywhere, Category="Loot", meta = (ClampMin = 0, ClampMax = 1))
	float PotionPower = 0.4f;

	/** Everything within this distance is picked up at once */
	UPROPERTY(EditAnywhere, Category="Loot", meta = (Units = "cm"))
	float PickUpRadius = 400.0f;

	/** Swords in the inventory */
	UPROPERTY(SaveGame, EditAnywhere, Category="Weapon")
	TArray<FName> OwnedWeapons;

	/** Table of swords, rows are FWeaponRow */
	UPROPERTY(EditAnywhere, Category="Weapon", meta = (RequiredAssetDataTags = "RowStructure=/Script/Yamurath.WeaponRow"))
	TObjectPtr<UDataTable> WeaponTable;

	/** Row of the equipped sword. Kept here so it survives the character's death */
	UPROPERTY(SaveGame, EditAnywhere, Category="Weapon")
	FName EquippedWeapon;

	/** Table of body armor, helmets, shields and boots, rows are FArmorRow */
	UPROPERTY(EditAnywhere, Category="Armor", meta = (RequiredAssetDataTags = "RowStructure=/Script/Yamurath.ArmorRow"))
	TObjectPtr<UDataTable> ArmorTable;

	/** Armor in the inventory */
	UPROPERTY(SaveGame, EditAnywhere, Category="Armor")
	TArray<FName> OwnedArmor;

	/** Armor on the body, at most one row for every slot */
	UPROPERTY(SaveGame, EditAnywhere, Category="Armor")
	TArray<FName> WornArmor;

	/** How many times the smith improved a sword or a piece of armor, +1 to +9 */
	UPROPERTY(SaveGame)
	TMap<FName, int32> Upgrades;

	/** Random properties of the found items */
	UPROPERTY(SaveGame)
	TMap<FName, FBonusList> Bonuses;

	/** Accepted quests and how much of them is done */
	UPROPERTY(SaveGame)
	TMap<FName, int32> ActiveQuests;

	/** Dialog or the quest journal, valid only while it is open */
	TSharedPtr<STalkPanel> TalkPanel;

	/** Co prave rika kovar, dokud je pred hracem okno vylepsovani */
	TSharedPtr<SWidget> Subtitle;

	/** Look of the worn body armor, kept loaded for the next respawn */
	UPROPERTY(Transient)
	TObjectPtr<USkeletalMesh> BodyLook;

	/** The open panel belongs to the smith, not to the inventory */
	bool bSmithOpen = false;

	/** Inventory panel, valid only while it is open */
	TSharedPtr<SInventoryPanel> InventoryPanel;

	/** Item lying on the anvil */
	FName SmithItem;

	/** Settings menu, valid only while it is open */
	TSharedPtr<SMetinMenu> MenuPanel;

	/** Title screen, valid only while it is open */
	TSharedPtr<SMetinTitle> TitlePanel;

	/** Camera of the title screen, placed in the world with the tag "Uvod". It flies to TitleGoal, close to the hero while we choose the character */
	TWeakObjectPtr<ACameraActor> TitleCamera;
	FTransform TitleHome;
	FTransform TitleView;
	FTransform TitleGoal;
	float TitleSway = 1.0f;
	bool bChoosing = false;

	/** Lights the hero's face, the sun shines from behind */
	TWeakObjectPtr<APointLight> TitleLight;

	/** The hero turns to the camera and back */
	float HeroYaw = 0.0f;
	bool bTurnHero = false;

	void MoveTitle(float DeltaTime);

	/** Everything marked SaveGame goes back to the values of a new character */
	void ResetProgress();

	/** Gives the hero the level, the gear and the name we have here */
	void DressHero();

	UPROPERTY(SaveGame)
	FString CharacterName;

	int32 ChosenSlot = 1;

	/** Metin style mouse: free cursor, only the right button captures the mouse to rotate the camera */
	void UseGameInput();

	/** Makes keys 1 to 4 work on the Czech keyboard */
	TSharedPtr<IInputProcessor> DigitRowInput;

	/** Last enemy we hit */
	TWeakObjectPtr<UStatsComponent> Target;

public:

	/** Constructor */
	ACombatPlayerController();

	/** Progress lives here, so it survives the character's death */
	UPROPERTY(SaveGame, VisibleAnywhere, BlueprintReadOnly, Category="Leveling")
	int32 Level = 1;

	/** Finished quests and the day they were finished, the daily ones are offered again the next day */
	UPROPERTY(SaveGame)
	TMap<FName, int32> DoneQuests;

	UPROPERTY(SaveGame, VisibleAnywhere, BlueprintReadOnly, Category="Leveling")
	int32 XP = 0;

	UPROPERTY(SaveGame, VisibleAnywhere, BlueprintReadOnly, Category="Loot")
	int32 Yang = 0;

	UPROPERTY(SaveGame, EditAnywhere, BlueprintReadOnly, Category="Loot")
	int32 HealthPotions = 5;

	UPROPERTY(SaveGame, EditAnywhere, BlueprintReadOnly, Category="Loot")
	int32 ManaPotions = 3;

	static constexpr int32 MaxUpgrade = 9;
	static constexpr int32 PotionPrice = 40;

	UFUNCTION(BlueprintPure, Category="Leveling")
	int32 GetXPToNextLevel() const;

	/** Adds XP and levels up as many times as it is enough for */
	UFUNCTION(BlueprintCallable, Category="Leveling")
	void GainXP(int32 Amount);

	/** Picks up all loot around the character */
	UFUNCTION(BlueprintCallable, Category="Loot")
	void PickUp();

	/** Opens or closes the settings menu and pauses the game */
	UFUNCTION(BlueprintCallable, Category="HUD")
	void ToggleMenu();

	/** Title screen over a live view of the village, the game starts with it */
	void OpenTitle();
	void CloseTitle();

	/** Up to four characters like in Metin, slots are counted from 1 */
	static constexpr int32 MaxCharacters = 4;

	/** Slot we play and save to, 0 until a character is chosen */
	int32 SaveSlot = 0;

	/** What the character screen shows about a slot. Level 0 is an empty slot, -1 a file that cannot be read */
	struct FCharacterInfo
	{
		FString Name;
		int32 Level = 0;
	};
	FCharacterInfo GetCharacter(int32 Slot) const { return Characters[Slot - 1]; }
	int32 GetChosenSlot() const { return ChosenSlot; }

	/** Camera goes to the hero and back to the village */
	void ShowCharacters(bool bShow);

	/** Dresses the hero as the character from the slot */
	void ChooseCharacter(int32 Slot);

	void DeleteCharacter(int32 Slot);

	/** Enters the world with the chosen character. An empty slot gets a new one with this name */
	void StartGame(const FString& NewName);

	/** Turns the player's own keys into the ones the game listens to */
	virtual bool InputKey(const FInputKeyEventArgs& Params) override;

	SMetinMenu* GetMenuPanel() const { return MenuPanel.Get(); }

	/** Every open window is drawn again in the new language */
	void SetLanguage(int32 NewLanguage);

	/** Saves the game and goes back to the title screen */
	void ReturnToTitle();
	SMetinTitle* GetTitlePanel() const { return TitlePanel.Get(); }

	/** Name over the character's head */
	const FString& GetCharacterName() const { return CharacterName; }
	void SetCharacterName(const FString& NewName);

	void SetTarget(UStatsComponent* NewTarget);

	/** Living enemy we hit last, or nothing once it is too far */
	const UStatsComponent* GetTarget() const;

	const TArray<FName>& GetOwnedWeapons() const { return OwnedWeapons; }

	/** Equips a sword from the weapon table */
	UFUNCTION(BlueprintCallable, Category="Weapon")
	void EquipWeapon(FName RowName);

	FName GetEquippedWeapon() const { return EquippedWeapon; }

	const UDataTable* GetWeaponTable() const { return WeaponTable; }

	/** Opens or closes the inventory */
	UFUNCTION(BlueprintCallable, Category="Weapon")
	void ToggleInventory();

	/** Opens the inventory or the smith's panel, or closes whatever is open */
	void TogglePanel(bool bSmith);

	const UDataTable* GetArmorTable() const { return ArmorTable; }

	const TArray<FName>& GetOwnedArmor() const { return OwnedArmor; }

	bool IsWorn(FName Item) const { return WornArmor.Contains(Item); }

	/** Puts on a piece of armor instead of the one in the same slot, if the level is high enough. Worn pieces are taken off, except the body armor */
	UFUNCTION(BlueprintCallable, Category="Armor")
	void WearArmor(FName RowName);

	/** Name with the upgrade, such as "Tygří zbroj +3" */
	FString GetItemName(FName Item) const;

	int32 GetUpgrade(FName Item) const { return Upgrades.FindRef(Item); }

	/** Every found piece is an item of its own: the second Tiger armor is called Tiger_0 and shares the table row with the first one */
	static FName RowOf(FName Item) { return FName(Item, NAME_NO_NUMBER_INTERNAL); }

	const FBonusList* GetBonuses(FName Item) const { return Bonuses.Find(Item); }

	/** Sum of one bonus over the sword in the hand and everything worn */
	float GetBonus(EItemBonus Kind) const;

	int32 GetItemLevel(FName Item) const;

	int32 GetSellPrice(FName Item) const;

	/** Sells an item that is not worn to the smith */
	void SellItem(FName Item);

	int32 GetRerollPrice(FName Item) const { return 3 * (30 + 25 * GetItemLevel(Item)); }

	/** The smith gives the item the same number of new random bonuses */
	void RerollBonuses(FName Item);

	/** Every upgrade adds a tenth of the item's stats */
	float GetUpgradePower(FName Item) const { return 1.0f + 0.1f * GetUpgrade(Item); }

	int32 GetUpgradePrice(FName Item) const;

	/** Chance of the next upgrade: 100 % for +1 down to 20 % for +9 */
	float GetUpgradeChance(FName Item) const { return 1.0f - 0.1f * GetUpgrade(Item); }

	/** The smith tries to improve the item. A failure takes one upgrade back, the item itself is never lost */
	void UpgradeItem(FName Item);

	/** Picks the item the smith will work on */
	void SelectForSmith(FName Item);

	FName GetSmithItem() const { return SmithItem; }

	void UseHealthPotion();

	void UseManaPotion();

	/** Buys one potion from the smith */
	void BuyPotion(bool bHealth);

	bool IsAtSmith() const;

	/** Quests, the content is in the table DT_Quests and the code in Combat/Quests.cpp */
	const UDataTable* GetQuestTable() const;
	const FQuestRow* FindQuest(FName Quest) const;
	EQuestState GetQuestState(FName Quest) const;
	const TMap<FName, int32>& GetActiveQuests() const { return ActiveQuests; }

	/** The most important quest this person has for us right now: finished, then offered, then the one in progress */
	FName GetQuestOf(const ASmith* Person) const;

	/** One line with the task and the progress */
	FString DescribeQuest(FName Quest) const;

	int32 GetQuestXP(const FQuestRow& Row) const;
	int32 GetQuestYang(const FQuestRow& Row) const;

	/** Something happened in the world that may move the accepted quests */
	void QuestEvent(EQuestKind Kind, FName What);

	void AcceptQuest(FName Quest);
	void FinishQuest(FName Quest);

	void OpenTalk(ASmith* Person);
	void CloseTalk();
	void ToggleJournal();
	void OpenForge();

	/** Jeden radek reci dole nad listou, okna ho nezakryji */
	void ShowSubtitle(const FString& Line, float Seconds);

	TSharedPtr<STalkPanel> GetTalkPanel() const { return TalkPanel; }

	bool IsSmithOpen() const { return bSmithOpen; }

	TSharedPtr<SInventoryPanel> GetInventoryPanel() const { return InventoryPanel; }

	/** Where the items lie in the inventory grid, counted by rows from the top left */
	UPROPERTY(SaveGame)
	TMap<FName, int32> BagSpots;

	/** Rebuilds the open inventory or smith window */
	void RefreshPanel();

	/** Writes everything marked SaveGame to the disk. Automated runs have their own file and never touch the player's */
	bool SaveProgress();
	bool LoadProgress(int32 Slot);

protected:

	FCharacterInfo Characters[MaxCharacters];

	/** Gameplay initialization */
	virtual void BeginPlay() override;

	/** Closes the smith's panel when the player walks away */
	virtual void PlayerTick(float DeltaTime) override;

	/** Cleanup */
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** Initialize input bindings */
	virtual void SetupInputComponent() override;

	/** Pawn initialization */
	virtual void OnPossess(APawn* InPawn) override;

public:

	/** Updates the character respawn transform */
	void SetRespawnTransform(const FTransform& NewRespawn);

protected:

	void ToggleMap();

	void AutoSave();

	/** Finishes the quests to reach some place */
	void CheckVisits();

	/** Nearest person we can talk to */
	ASmith* FindPerson() const;

	bool IsWeapon(FName Item) const;

	/** Puts a new item in the inventory. A second plain piece is sold on the spot, false means there is no room */
	bool AddItem(FName Row, const FBonusList& NewBonuses);

	/** Gives the bonuses and the look of the worn armor to the character */
	void ApplyArmor();

	void UseSkill(int32 Index);

	/** Called if the possessed pawn is destroyed */
	UFUNCTION()
	void OnPawnDestroyed(AActor* DestroyedActor);

	/** Returns true if the player should use UMG touch controls */
	bool ShouldUseTouchControls() const;

};
